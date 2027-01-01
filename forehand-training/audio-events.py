"""Local audio onset candidates only. No automatic contact labels."""
import sys,json,subprocess
import numpy as np

def peaks(x,offset):
    n=len(x)//96
    if n<15:return []
    rms=np.sqrt(np.mean(x[:n*96].reshape(n,96)**2,axis=1))
    db=20*np.log10(1e-7+rms)
    found=[]
    for i in range(10,n-2):
        jump=db[i]-np.median(db[i-10:i])
        if jump>=10 and db[i]>-45 and db[i]>=max(db[i-1:i+3]):
            ms=round(offset+i*4)
            if found and ms-found[-1]['ms']<80:continue
            found.append(dict(ms=ms,rise_db=round(float(jump),1)))
    return found
def scan(path):
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',path]))['streams']
    starts={}
    for s in streams:starts.setdefault(s['codec_type'],s.get('start_time'))
    if not starts.get('audio') or not starts.get('video'):raise ValueError('缺音轨或起始时间')
    offset=(float(starts['audio'])-float(starts['video']))*1000
    data=subprocess.check_output(['ffmpeg','-v','error','-i',path,'-map','0:a:0','-ar','24000','-ac','1','-f','f32le','-'])
    return dict(source='audio-candidate',offset_ms=round(offset,3),events=peaks(np.frombuffer(data,'<f4'),offset))
if __name__=='__main__':
    if len(sys.argv)==1:
        x=np.zeros(24000);x[9600:9696]=.5
        assert peaks(x,69)[0]['ms']==469 and not peaks(x*0,0)
        print('audio checks OK')
    else:print(json.dumps(scan(sys.argv[1])))
