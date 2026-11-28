"""Identificación de banda: simulación reproducible o protocolo PWM experimental.
El detector original se importa; no se ejecuta su máquina de estados.
"""
from __future__ import annotations
import argparse, csv, json, math, queue, random, statistics, threading, time, uuid
from pathlib import Path
from datetime import datetime
import numpy as np

# Excel se exporta al terminar, nunca durante el lazo de control.

BASE = Path(__file__).resolve().parent
FIELDS = 't_s frame_idx exp_id seg_id duty_cmd u_V_est u_V_medido x_px x_cm valido'.split()


def effective(u, dz):
    return math.copysign(max(abs(u)-dz, 0), u)


class Voltage:
    """Duty con signo [-255,255]. Tabla opcional: [duty absoluto 0..255, V]."""
    def __init__(self, supply, table, limit):
        self.supply, self.limit = float(supply), float(limit)
        if not (0 < self.supply and 0 < self.limit <= 6):
            raise ValueError('Fuente o límite inválido')
        self.table = np.array(table if table is not None else [[0,0],[255,supply]], float)
        if (self.table.ndim != 2 or self.table.shape[1] != 2 or len(self.table)<2
                or not np.isfinite(self.table).all() or not np.array_equal(self.table[0],[0,0])
                or self.table[-1,0]!=255 or np.any(np.diff(self.table,axis=0)<=0)):
            raise ValueError('Tabla debe iniciar [0,0], terminar duty 255 y crecer estrictamente')
    def convert(self,u):
        if abs(u)>min(self.limit,self.table[-1,1])+1e-9:
            raise ValueError(f'Voltaje {u} fuera de capacidad de la fuente/tabla')
        # Redondeo hacia abajo para no exceder el límite solicitado.
        d=int(np.floor(np.interp(abs(u),self.table[:,1],self.table[:,0])+1e-9))
        v=float(np.interp(d,self.table[:,0],self.table[:,1]))
        if abs(u)>=3 and v<3 and d<255:
            next_v=float(np.interp(d+1,self.table[:,0],self.table[:,1]))
            if next_v<=self.limit: d,v=d+1,next_v
            else: raise ValueError("No hay duty representable entre 3 V y el límite")
        return (-d,-v) if u<0 else (d,v)


def segments(kind,c,rng):
    """Segmentos (voltaje inicial, final, duración); rampa sólo para deadzone."""
    if kind=='steps':
        p=c[kind]; out=[]
        for v in p['levels_V']:
            for u in (v,-v):
                out += [(u,u,p['pulse_s']),(0,0,p['pause_s'])]
        return [(0,0,p['pause_s'])]+out
    if kind=='randlevels':
        p=c[kind]; out=[(0,0,1.5)]; left=p['duration_s']
        while left>1e-8:
            lo,hi=p['hold_min_s'],p['hold_max_s']
            if left<=hi: h=left
            else: h=rng.uniform(lo,min(hi,left-lo))
            if not lo-1e-8<=h<=hi+1e-8: raise ValueError('Duración aleatoria incompatible con intervalos')
            v=rng.choice(p['levels_V']); out.append((v,v,h)); left-=h
        return out+[(0,0,1.5)]
    p=c[kind]; v=p['ramp_max_V']; h=p['ramp_s']; z=p['pause_s']
    return [(0,0,z),(0,v,h),(0,0,z),(0,-v,h),(0,0,z)]


class Schedule:
    def __init__(self,kind,c,rng):
        self.kind,self.c=kind,c; self.parts=segments(kind,c,rng)
        self.ends=np.cumsum([p[2] for p in self.parts]); self.seg=-1
        self.sign=1; self.cut=False; self.cuts=[]; self.flips=[]
    def get(self,t,x):
        i=int(np.searchsorted(self.ends,t+1e-10,side='right'))
        if i>=len(self.parts): return i,0,True
        a,b,d=self.parts[i]; start=0 if i==0 else self.ends[i-1]
        lo=self.c['x_min']+self.c['margin_cm']; hi=self.c['x_max']-self.c['margin_cm']
        if i!=self.seg:
            self.seg=i; self.sign=1; self.cut=False
            if self.kind!='deadzone' and ((x<=lo and b<0) or (x>=hi and b>0)):
                self.sign=-1; self.flips.append(i)
        u=self.sign*(a+(b-a)*max(0,min(1,(t-start)/d)))
        # No invertir una rampa: un tramo truncado queda explícito en metadatos.
        if (x<=lo and u<0) or (x>=hi and u>0):
            if not self.cut: self.cuts.append(i)
            self.cut=True
        return i,0 if self.cut else u,False


class Run:
    def __init__(self,c,kind,rep,sim,voltage):
        self.c,self.kind,self.rep,self.sim,self.voltage=c,kind,rep,sim,voltage
        self.started_at=datetime.now().astimezone().isoformat()
        self.id=datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'_'+uuid.uuid4().hex[:6]
        root=Path(c['output_dir']); root=root if root.is_absolute() else BASE/root
        self.path=root/('sim' if sim else 'real')/('ajuste' if rep%2 else 'validacion')
        self.path.mkdir(parents=True,exist_ok=True)
        self.base=self.path/f'{kind}_{self.id}_r{rep:02d}'
        self.rows=[]; self.orders=[]; self.reason='completo'; self.camera={}
        self.rng=random.Random(c['sim']['seed']+rep+{'steps':0,'randlevels':100,'deadzone':200}[kind])
        self.schedule=Schedule(kind,c,self.rng)
        self.file=self.base.with_suffix('.csv').open('w',newline='',encoding='utf-8')
        self.writer=csv.writer(self.file); self.writer.writerow(FIELDS)
    def row(self,t,i,seg,d,u,xpx,x):
        r=[round(t,9),i,self.id,seg,d,u,'',xpx if xpx is not None else '',x if x is not None else '',int(x is not None)]
        self.writer.writerow(r); self.rows.append(r)
        if i%30==0: self.file.flush()
    def order(self,t,seg,d,u,seq='',ack_t='',micros=''):
        self.orders.append([t,seg,d,u,seq,ack_t,micros])
    def finish(self):
        self.file.close()
        with self.base.with_name(self.base.name+'_ordenes.csv').open('w',newline='') as f:
            w=csv.writer(f); w.writerow(['t_s','seg_id','duty_cmd','u_V_est','seq','ack_t_s','esp_micros']); w.writerows(self.orders)
        dt=np.diff([r[0] for r in self.rows]); fps=float(1/np.mean(dt)) if len(dt) and np.mean(dt)>0 else None
        meta=dict(exp_id=self.id,experimento=self.kind,repeticion=self.rep,sim=self.sim,estado=self.reason,
                  fecha_hora_inicio=self.started_at,fecha_hora_fin=datetime.now().astimezone().isoformat(),fps_medido=fps,
                  intervalos_s={'media':float(np.mean(dt)),'desviacion':float(np.std(dt)),'maximo':float(np.max(dt))} if len(dt) else {},
                  cuadros_invalidos=sum(r[-1]==0 for r in self.rows),cortes_seguridad=self.schedule.cuts,
                  inversiones_seguridad=self.schedule.flips,Vsupply=self.voltage.supply,tabla_duty_V=self.voltage.table.tolist(),
                  calibracion=self.c['calibration'] if not self.sim else {'px_por_cm':self.c['sim']['pixels_per_cm']},
                  camara=self.camera,parametros=self.c)
        self.base.with_suffix('.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False))
        import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
        fig,ax=plt.subplots(2,1,sharex=True,figsize=(10,5))
        if self.orders: ax[0].step([r[0] for r in self.orders],[r[3] for r in self.orders],where='post')
        if self.rows: ax[1].plot([r[0] for r in self.rows],[r[8] if r[-1] else np.nan for r in self.rows],lw=1)
        ax[0].set_ylabel('Voltaje est. (V)'); ax[1].set_ylabel('Posición (cm)'); ax[1].set_xlabel('Tiempo (s)')
        for a in ax: a.grid(alpha=.3)
        fig.suptitle(f'{self.kind} | {self.reason}'); fig.tight_layout(); fig.savefig(self.base.with_suffix('.png'),dpi=130); plt.close(fig)
        # El CSV queda como respaldo incluso si falla la escritura del Excel.
        import xlsxwriter
        with xlsxwriter.Workbook(str(self.base.with_suffix('.xlsx'))) as wb:
            header=wb.add_format({'bold':True,'bg_color':'#17617D','font_color':'#FFFFFF'})
            number=wb.add_format({'num_format':'0.000000'})
            for name, cols, data in [('Datos',FIELDS,self.rows),('Ordenes',['t_s','seg_id','duty_cmd','u_V_est','seq','ack_t_s','esp_micros'],self.orders)]:
                sh=wb.add_worksheet(name); sh.write_row(0,0,cols,header); sh.freeze_panes(1,0)
                for i,row in enumerate(data,1):
                    for j,value in enumerate(row):
                        if value is not None and value!='': sh.write(i,j,value,number if isinstance(value,float) else None)
                sh.autofilter(0,0,len(data),len(cols)-1); sh.set_column(0,len(cols)-1,17)
                if name=='Datos': sh.set_column(2,2,36)
            sh=wb.add_worksheet('Metadatos'); sh.write_row(0,0,['Parametro','Valor'],header); sh.set_column(0,0,32); sh.set_column(1,1,90)
            for i,(k,v) in enumerate(meta.items(),1): sh.write_row(i,0,[k,v if isinstance(v,(int,float,str,bool)) else json.dumps(v,ensure_ascii=False)])
        print(self.base, self.reason, f'fps={fps}')


def simulate(r):
    """Reloj virtual determinista; integrar exactamente cada cambio retardado."""
    c=r.c; p=c['sim']; ts=1/c['fps']; x=(c['x_min']+c['x_max'])/2
    rng=np.random.default_rng(p['seed']+r.rep+{'steps':0,'randlevels':100,'deadzone':200}[r.kind]); delayed=[]; applied=0.; last=0.; d0=None; s0=None; j=0
    i=0
    while True:
        t=i*ts
        while j<len(delayed) and delayed[j][0]<=t+1e-12:
            tt,uu=delayed[j]; x+=p['K']*effective(applied,p['deadzone_V'])*(tt-last); last=tt; applied=uu; j+=1
        x+=p['K']*effective(applied,p['deadzone_V'])*(t-last); last=t
        obs=float(x+rng.normal(0,p['noise_cm'])); seg,u,done=r.schedule.get(t,obs)
        if not c['x_min']<=obs<=c['x_max']:
            r.reason='fuera_rango'; u=0; done=True
        d,v=r.voltage.convert(u)
        if d!=d0 or seg!=s0:
            r.order(t,seg,d,v); delayed.append((t+p['delay_s'],v)); d0,s0=d,seg
        r.row(t,i,seg,d,v,obs*p['pixels_per_cm'],obs)
        if done: break
        i+=1


class Capture(threading.Thread):
    """Captura y timestamp de entrega del driver; no equivale al inicio de exposición."""
    def __init__(self,cam):
        super().__init__(daemon=True); self.cam=cam; self.q=queue.Queue(maxsize=4); self.stop=threading.Event(); self.error=None
    def run(self):
        i=0
        try:
            while not self.stop.is_set():
                ok,im=self.cam.read(); t=time.perf_counter()
                if not ok: raise RuntimeError('falló cámara')
                try: self.q.put_nowait((i,t,im))
                except queue.Full: raise RuntimeError('cola llena: detector demasiado lento')
                i+=1
        except Exception as e: self.error=str(e)


class Motor:
    """Protocolo NUEVO; exige eco explícito y handshake. No usa D para experimentar."""
    def __init__(self,port,baud):
        import serial
        self.s=serial.Serial(port,baud,timeout=.005,write_timeout=.05); self.seq=0; self.buf=b''
        try:
            time.sleep(2); self.s.reset_input_buffer(); self.s.write(b'HELLO\n')
            deadline=time.perf_counter()+1
            while time.perf_counter()<deadline:
                if 'BANDA_PWM_V1' in self.s.readline().decode('ascii',errors='ignore'): return
            raise RuntimeError('Firmware experimental no confirmado; motor no habilitado')
        except BaseException:
            self.close(); raise
    def send(self,d,on_sent=None):
        self.seq+=1; seq=self.seq; t=time.perf_counter(); self.s.write(f'P,{seq},{d}\n'.encode())
        if on_sent: on_sent(t,seq)
        deadline=t+.065
        while time.perf_counter()<deadline:
            self.buf+=self.s.read(self.s.in_waiting or 1)
            while b'\n' in self.buf:
                line,self.buf=self.buf.split(b'\n',1)
                try:
                    typ,s,v,us=line.decode().strip().split(',')
                    if typ=='ACK' and int(s)==seq:
                        if int(v)!=d: raise RuntimeError('eco duty distinto del solicitado')
                        return t,seq,time.perf_counter(),int(us)
                except (ValueError,UnicodeError): pass
        raise RuntimeError('sin ACK del ESP32')
    def close(self):
        try:
            self.s.write(b'S\n'); self.s.write(f'P,{self.seq+1},0\n'.encode())
        finally: self.s.close()


def open_camera(c):
    import cv2, vision_banda as vision
    cc=c['camera']; idx=cc.get('index')
    if idx is None:
        info=vision.seleccionar_camara(); cc['index']=info['indice']; cam=vision.abrir_camara(info)
    else: cam=vision.abrir_camara({'indice':idx})
    settings={}
    for name,prop,val in [('autofocus',cv2.CAP_PROP_AUTOFOCUS,0),('fps',cv2.CAP_PROP_FPS,c['fps']),('autoexposure',cv2.CAP_PROP_AUTO_EXPOSURE,cc['auto_exposure_off_value']),('exposure',cv2.CAP_PROP_EXPOSURE,cc['manual_exposure']),('focus',cv2.CAP_PROP_FOCUS,cc['manual_focus'])]:
        settings[name]={'solicitado':val,'aceptado':bool(cam.set(prop,val)) if val is not None else False,'leido':cam.get(prop)}
    return cam,settings


def calibrate(c,path,length):
    """Dos puntos que representan posiciones seguras del CENTRO del cubo."""
    import cv2
    if length is None or length<=2*c['margin_cm']: raise ValueError('Indique --length-cm: distancia medida entre los dos centros extremos seguros (>20 cm).')
    cam,_=open_camera(c); clicks=[]; win='Calibracion - extremos seguros del centro del cubo'
    try:
        cv2.namedWindow(win,cv2.WINDOW_NORMAL); cv2.resizeWindow(win,1100,650)
        def mouse(event,x,y,flags,param):
            if event==cv2.EVENT_LBUTTONDOWN and len(clicks)<2: clicks.append(x)
        cv2.setMouseCallback(win,mouse)
        print('Motor sin alimentar. Clic en centro seguro izquierdo y luego derecho. ENTER guarda; R reinicia; Q cancela.')
        while True:
            ok,im=cam.read()
            if not ok: raise RuntimeError('sin camara')
            h,w=im.shape[:2]
            for x in clicks: cv2.line(im,(x,0),(x,h-1),(0,200,255),2)
            cv2.imshow(win,im); key=cv2.waitKey(1)&255
            if key in (27,ord('q')): raise KeyboardInterrupt
            if key==ord('r'): clicks.clear()
            if key in (10,13) and len(clicks)==2 and clicks[1]-clicks[0]>30:
                c['calibration']={'px0':clicks[0],'px1':clicks[1],'cm0':0.,'cm1':length,'frame_width':w,'frame_height':h}
                c['x_min']=0.; c['x_max']=length
                path.write_text(json.dumps(c,indent=2),encoding='utf-8'); print('Calibracion guardada:',path); return
    finally: cam.release(); cv2.destroyAllWindows()


class Tracker(threading.Thread):
    """Reutiliza el detector QR inicial; luego plantilla local sin decodificar cada cuadro.
    No actualiza la plantilla: limita deriva. Si no hay coincidencia, marca inválido.
    """
    def __init__(self,cap,template,center,c):
        super().__init__(daemon=True); self.cap=cap; self.template=template; self.center=center; self.c=c
        self.q=queue.Queue(maxsize=12); self.stop=threading.Event(); self.error=None
    def run(self):
        import cv2
        try:
            th,tw=self.template.shape; cx,cy=self.center
            while not self.stop.is_set():
                try: i,t,im=self.cap.q.get(timeout=.05)
                except queue.Empty: continue
                gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY); h,w=gray.shape
                pad=max(45,int(tw*1.4)); x0=max(0,int(cx-tw/2-pad)); x1=min(w,int(cx+tw/2+pad)); y0=max(0,int(cy-th/2-pad//2)); y1=min(h,int(cy+th/2+pad//2))
                roi=gray[y0:y1,x0:x1]; px=None
                if roi.shape[0]>=th and roi.shape[1]>=tw:
                    score=cv2.matchTemplate(roi,self.template,cv2.TM_CCOEFF_NORMED); _,quality,_,pt=cv2.minMaxLoc(score)
                    if quality>=self.c['camera'].get('tracking_min_score',.76):
                        nx=x0+pt[0]+tw/2; ny=y0+pt[1]+th/2
                        if abs(nx-cx)<=pad and abs(ny-cy)<=pad/2: cx,cy=nx,ny; px=float(cx)
                self.q.put_nowait((i,t,im,px))
        except Exception as e: self.error=str(e)


def hardware(r):
    import cv2, vision_banda as vision
    c=r.c; cal=c['calibration']; cam=motor=cap=tracker=None; t0=None; last_seg=-1; last_d=0; last_send=0.; win='Experimento - Q o ESC para detener'
    try:
        cam,r.camera=open_camera(c)
        if (int(cam.get(cv2.CAP_PROP_FRAME_WIDTH)),int(cam.get(cv2.CAP_PROP_FRAME_HEIGHT)))!=(cal['frame_width'],cal['frame_height']): raise RuntimeError('Resolucion distinta de calibracion')
        port=c['serial']['port'] or vision.listar_puertos_serial()
        motor=Motor(port,c['serial']['baud']); motor.send(0); motor.close(); motor=None
        cv2.namedWindow(win,cv2.WINDOW_NORMAL); cv2.resizeWindow(win,1100,650)
        det=cv2.QRCodeDetector()
        def cm(px): return cal['cm0']+(px-cal['px0'])*(cal['cm1']-cal['cm0'])/(cal['px1']-cal['px0'])
        print('Coloque el cubo en el centro, retire las manos, despeje la banda. ESPACIO inicia; Q cancela.')
        while True:
            ok,im=cam.read()
            if not ok: raise RuntimeError('fallo camara')
            if im.shape[:2]!=(cal['frame_height'],cal['frame_width']): raise RuntimeError('Resolucion real distinta de calibracion')
            cubo=vision.detectar_cubo(im,det); preview=im.copy(); ready=False
            if cubo and cubo.get('texto'):
                px=cubo['centro'][0]; ready=c['x_min']+c['margin_cm']<cm(px)<c['x_max']-c['margin_cm']; cv2.polylines(preview,[cubo['poligono']],True,(0,255,0),2)
            for xx in [cal['px0'],cal['px1']]: cv2.line(preview,(int(xx),0),(int(xx),im.shape[0]-1),(0,160,255),2)
            cv2.putText(preview,'ESPACIO inicia' if ready else 'QR al centro de banda',(10,30),cv2.FONT_HERSHEY_SIMPLEX,.7,(0,255,0) if ready else (0,0,255),2)
            cv2.imshow(win,preview); key=cv2.waitKey(1)&255
            if key in (27,ord('q'),ord('Q')): raise KeyboardInterrupt
            if key==32 and ready: break
        x,y,w,h=cubo['caja']; template=cv2.cvtColor(im[y:y+h,x:x+w],cv2.COLOR_BGR2GRAY).copy(); center=(x+w/2,y+h/2)
        if min(template.shape)<15 or template.std()<20: raise RuntimeError('QR demasiado pequeno o sin contraste')
        motor=Motor(port,c['serial']['baud']); motor.send(0)
        cap=Capture(cam); tracker=Tracker(cap,template,center,c); cap.start(); tracker.start()
        # Antes del movimiento se mide la frecuencia de seguimiento sin motor activo.
        fresh=[]; deadline=time.perf_counter()+3
        while len(fresh)<8 and time.perf_counter()<deadline:
            if cap.error or tracker.error: raise RuntimeError(cap.error or tracker.error)
            try: i,stamp,frame,px=tracker.q.get(timeout=.05)
            except queue.Empty: continue
            if px is None or not c['x_min']+c['margin_cm']<cm(px)<c['x_max']-c['margin_cm']: raise RuntimeError('seguimiento inicial invalido')
            fresh.append(stamp); cv2.imshow(win,frame)
            if cv2.waitKey(1)&255 in (27,ord('q'),ord('Q')): raise KeyboardInterrupt
        if len(fresh)<8 or max(np.diff(fresh))>.12: raise RuntimeError('camara demasiado lenta para watchdog de 200 ms; reduzca resolucion o ajuste exposicion')
        # HELLO anterior pudo caducar mientras se comprobaba la camara: rearmar a cero.
        motor.s.reset_input_buffer(); motor.s.write(b'HELLO\n'); end=time.perf_counter()+.1
        while time.perf_counter()<end:
            if b'BANDA_PWM_V1' in motor.s.readline(): break
        else: raise RuntimeError('no se pudo rearmar PWM')
        motor.send(0); t0=time.perf_counter(); r.order(0,-1,0,0); last_stamp=t0; last_valid=t0; last_x=cm(px); lost=0; last_send=t0
        while True:
            now=time.perf_counter()
            if cap.error or tracker.error: raise RuntimeError(cap.error or tracker.error)
            # El watchdog solo se renueva con observaciones recientes.
            if now-last_stamp>.14 or now-last_valid>.14: raise RuntimeError('sin seguimiento reciente; motor detenido')
            try: idx,stamp,frame,px=tracker.q.get_nowait()
            except queue.Empty: pass
            else:
                if stamp>=t0:
                    if now-stamp>.12: raise RuntimeError('cuadro demasiado antiguo')
                    last_stamp=stamp; t=stamp-t0; xx=cm(px) if px is not None else None
                    old=next((o for o in reversed(r.orders) if o[0]<=t+1e-9),[0,-1,0,0]); r.row(t,idx,old[1],old[2],old[3],px,xx)
                    lost=lost+1 if xx is None else 0
                    if lost>=c['max_lost_frames']: raise RuntimeError('QR perdido')
                    if xx is not None:
                        if not c['x_min']<=xx<=c['x_max']: raise RuntimeError('fuera de rango')
                        last_x=xx; last_valid=stamp; cv2.circle(frame,(int(px),int(center[1])),6,(0,255,0),2)
                    cv2.putText(frame,f'x={last_x:.2f} cm | PWM={last_d} | Q=PARO',(10,30),cv2.FONT_HERSHEY_SIMPLEX,.7,(0,255,255),2); cv2.imshow(win,frame)
            if cv2.waitKey(1)&255 in (27,ord('q'),ord('Q'),32): raise KeyboardInterrupt
            now=time.perf_counter(); seg,v,done=r.schedule.get(now-t0,last_x)
            if lost: v=0
            d,u=r.voltage.convert(0 if done else v)
            if d!=last_d or seg!=last_seg or now-last_send>=c['serial']['heartbeat_s'] or done:
                sent,seq,ack,us=motor.send(d,lambda ts,sq:r.order(ts-t0,seg,d,u,sq)); r.orders[-1][5:]=[ack-t0,us]; last_d,last_seg,last_send=d,seg,sent
            if done: break
            time.sleep(.001)
    finally:
        if motor is not None:
            try:
                sent,seq,ack,us=motor.send(0,lambda ts,sq:r.order(ts-t0,last_seg,0,0,sq) if t0 is not None else None)
                if t0 is not None: r.orders[-1][5:]=[ack-t0,us]
            except Exception: pass
            try: motor.close()
            except Exception: pass
        if tracker: tracker.stop.set(); tracker.join(timeout=.3)
        if cap: cap.stop.set(); cap.join(timeout=.3)
        if cam: cam.release()
        cv2.destroyAllWindows()


def main():
    p=argparse.ArgumentParser(); p.add_argument('experiment',choices=['steps','randlevels','deadzone','all','calibrate']); p.add_argument('--sim',action='store_true'); p.add_argument('--config',type=Path,default=BASE/'config.json'); p.add_argument('--reps',type=int); p.add_argument('--duration',type=float); p.add_argument('--pulse',type=float); p.add_argument('--levels',type=float,nargs='+'); p.add_argument('--vsupply',type=float); p.add_argument('--length-cm',type=float); p.add_argument('--camera',type=int); p.add_argument('--port'); p.add_argument('--confirm-hardware',action='store_true'); a=p.parse_args()
    c=json.loads(a.config.read_text());
    if a.vsupply is not None: c['Vsupply']=a.vsupply
    if a.camera is not None: c['camera']['index']=a.camera
    if a.port is not None: c['serial']['port']=a.port
    if a.experiment=='calibrate': calibrate(c,a.config,a.length_cm); return
    reps=a.reps if a.reps is not None else c['repetitions']
    if a.duration is not None: c['randlevels']['duration_s']=a.duration
    if a.pulse is not None: c['steps']['pulse_s']=a.pulse
    if a.levels is not None: c['steps']['levels_V']=a.levels
    if reps<1 or c['fps']<=0 or c['max_lost_frames']<1 or not 0<c['margin_cm']<(c['x_max']-c['x_min'])/2: p.error('parámetros inválidos')
    if c['steps']['pause_s']<1.5 or c['steps']['pulse_s']<=0 or c['randlevels']['duration_s']<=0 or c['deadzone']['ramp_s']<=0: p.error('duraciones inválidas')
    if any(not 3<=v<=6 for v in c['steps']['levels_V']) or any(v!=0 and not 3<=abs(v)<=6 for v in c['randlevels']['levels_V']): p.error('niveles fuera de 3–6 V')
    if not 0<c['randlevels']['hold_min_s']<=c['randlevels']['hold_max_s'] or c['randlevels']['duration_s']<c['randlevels']['hold_min_s'] or not 0<c['deadzone']['ramp_max_V']<=6: p.error('rampa/hold inválidos')
    if not a.sim:
        cal=c['calibration']; vals=[cal[k] for k in ('px0','px1','cm0','cm1','frame_width','frame_height')]
        if not a.confirm_hardware or c['Vsupply'] is None or None in vals or cal['px0']==cal['px1'] or cal['cm0']==cal['cm1']:
            p.error('hardware bloqueado: confirme firmware, Vsupply y calibración medida; use --confirm-hardware solo tras verificar los sentidos D/I y la zona libre')
    if not a.sim and not 3<=c['Vsupply']<=6: p.error('Fuente medida debe estar entre 3 y 6 V para esta configuracion')
    voltage=Voltage(c['sim']['Vsupply'] if a.sim else c['Vsupply'],None if a.sim else c['duty_voltage_table'],c['max_voltage'])
    for kind in (['steps','randlevels','deadzone'] if a.experiment=='all' else [a.experiment]):
        for _,b,_ in segments(kind,c,random.Random(0)): voltage.convert(b)
        for rep in range(1,reps+1):
            r=Run(c,kind,rep,a.sim,voltage)
            try: (simulate if a.sim else hardware)(r)
            except KeyboardInterrupt: r.reason='paro_operador'
            except Exception as e: r.reason='error: '+str(e)
            finally: r.finish()
            if r.reason!='completo': raise SystemExit(r.reason)

if __name__=='__main__': main()
