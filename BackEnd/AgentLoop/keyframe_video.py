"""Delivery renderer; no model calls, website mutation or inserted static holds."""
import copy
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from .keyframe_render import EVENT_STYLES, normalize_frame, draw_frame, load_font


def output_paths(output):
    root=Path(output).resolve()
    return {'video':root/'highlights.mp4','json':root/'results.json','keyframes':root/'keyframes'}


def timeline_plan(frames,fps,count):
    if fps<=0 or count<=0:raise ValueError('Invalid source frame rate/count')
    windows=[]
    for frame in sorted(frames,key=lambda f:f['source_ms']):
        a=max(0,round((frame['source_ms']/1000-.5)*fps));b=min(count,round((frame['source_ms']/1000+.5)*fps))
        if a>=b:continue
        if windows and a<=windows[-1][1]:windows[-1][1]=max(windows[-1][1],b)
        else:windows.append([a,b])
    plan=[];cursor=0
    for a,b in windows:
        if cursor<a:plan.append((cursor,a,1))
        plan.append((a,b,4));cursor=b
    if cursor<count:plan.append((cursor,count,1))
    segments=[];end=0
    for a,b,repeats in plan:
        start=end;end+=(b-a)*repeats
        segments.append({'type':'slow_motion' if repeats==4 else 'source','speed':1/repeats,
            'source_start_ms':round(a/fps*1000),'source_end_ms':round(b/fps*1000),
            'output_start_ms':round(start/fps*1000),'output_end_ms':round(end/fps*1000),
            'source_frame_start':a,'source_frame_end_exclusive':b,'output_frame_start':start,'output_frame_end_exclusive':end})
    return segments


def map_time(source_ms,segments,fps):
    index=max(0,source_ms/1000*fps)
    for s in segments:
        if s['source_frame_start']<=index<s['source_frame_end_exclusive']:
            return round((s['output_frame_start']+(index-s['source_frame_start'])/s['speed'])/fps*1000)
    return segments[-1]['output_end_ms']


def ffmpeg_binary():
    found=shutil.which('ffmpeg')
    if found:return found
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def probe(video):
    ffprobe=shutil.which('ffprobe')
    if not ffprobe:raise FileNotFoundError('ffprobe is required for source metadata')
    return json.loads(subprocess.check_output([ffprobe,'-v','error','-show_streams','-of','json',str(video)]))


def _read_exact(stream,size):
    chunks=[];remaining=size
    while remaining:
        data=stream.read(remaining)
        if not data:break
        chunks.append(data);remaining-=len(data)
    if remaining and chunks:raise ValueError('Truncated decoded video frame')
    return b''.join(chunks)


def _tracks(video,frames,fps,count,width,height,ff):
    """Approximate local patch following, clipped to 500ms and stopped on cuts."""
    from PIL import Image,ImageChops,ImageStat
    gw=min(320,width);gh=max(1,round(height*gw/width));size=gw*gh
    wanted=set()
    for f in frames:
        base=min(count-1,round(f['source_ms']/1000*fps));radius=round(fps*.5)
        wanted.update(range(max(0,base-radius),min(count,base+radius+1)))
    cache={}
    with tempfile.TemporaryFile() as error:
        decoder=subprocess.Popen([ff,'-v','error','-i',str(video),'-an','-vf',f'scale={gw}:{gh}',
            '-vsync','0','-f','rawvideo','-pix_fmt','gray','pipe:1'],stdout=subprocess.PIPE,stderr=error)
        try:
            index=0
            while True:
                raw=_read_exact(decoder.stdout,size)
                if not raw:break
                if index in wanted:cache[index]=Image.frombytes('L',(gw,gh),raw)
                index+=1
            if decoder.wait()!=0:raise RuntimeError('Tracking decode failed')
        finally:
            decoder.stdout.close()
            if decoder.poll() is None:decoder.kill();decoder.wait()
    tracks={}
    for f in frames:
        base=min(count-1,round(f['source_ms']/1000*fps));initial=f['visualization']['focus_markers'];per={base:initial}
        for direction in (-1,1):
            previous=base;markers=copy.deepcopy(initial)
            for step in range(1,round(fps*.5)+1):
                current=base+direction*step
                if current not in cache or previous not in cache:break
                if ImageStat.Stat(ImageChops.difference(cache[previous],cache[current])).mean[0]>48:break
                continued=[]
                for marker in markers:
                    if marker['body_xy'] is None:continue
                    x,y=round(marker['body_xy'][0]*gw),round(marker['body_xy'][1]*gh)
                    if not (14<=x<gw-14 and 16<=y<gh-16):continue
                    template=cache[previous].crop((x-7,y-9,x+7,y+9))
                    if ImageStat.Stat(template).stddev[0]<5:continue
                    candidates=[]
                    for dx in range(-6,7,2):
                        for dy in range(-6,7,2):
                            patch=cache[current].crop((x+dx-7,y+dy-9,x+dx+7,y+dy+9))
                            difference=ImageStat.Stat(ImageChops.difference(template,patch)).mean[0]
                            candidates.append((difference,abs(dx)+abs(dy),dx,dy))
                    score,_,dx,dy=min(candidates)
                    if score>30:continue
                    moved=copy.deepcopy(marker)
                    for key in ('body_xy','foot_xy'):
                        if moved[key] is not None:moved[key]=[moved[key][0]+dx/gw,moved[key][1]+dy/gh]
                    if any(point is not None and any(v<0 or v>1 for v in point) for point in (moved['body_xy'],moved['foot_xy'])):continue
                    moved['position_source']='short_range_patch_tracking_approximation';continued.append(moved)
                if not continued:break
                per[current]=continued;markers=continued;previous=current
        tracks[f['id']]=per
    return tracks


def render_delivery(video,frames,metadata,output):
    """Write only beneath the requested run output; preserve all original frames."""
    from PIL import Image
    video=Path(video).resolve();paths=output_paths(output);root=paths['json'].parent
    paths['keyframes'].mkdir(parents=True,exist_ok=True)
    info=probe(video);stream=next(s for s in info['streams'] if s['codec_type']=='video')
    width,height=int(stream['width']),int(stream['height'])
    numerator,denominator=map(int,stream['avg_frame_rate'].split('/'));fps=numerator/denominator
    count=int(metadata.get('frame_count') or stream.get('nb_frames') or round(metadata['duration_ms']/1000*fps))
    frames=[normalize_frame(f) for f in frames];approved=[f for f in frames if f.get('review',{}).get('approved',False)]
    segments=timeline_plan(approved,fps,count);ff=ffmpeg_binary()
    font=load_font(max(10,round(34*min(width/1920,height/1080))))
    tracks=_tracks(video,approved,fps,count,width,height,ff)
    for f in frames:
        start=max(0,f['source_ms']-500);end=min(round(count/fps*1000),f['source_ms']+500)
        f.update(output_time_ms=map_time(f['source_ms'],segments,fps),output_start_ms=map_time(start,segments,fps),output_end_ms=map_time(end,segments,fps))
        f['playback']={'kind':'slow_motion' if f in approved else 'source','speed':.25 if f in approved else 1,'source_window_ms':[start,end]}
        if f not in approved:
            f['visualization']['image']=None
            continue
        with Image.open(root/(f['id']+'.jpg')) as raw:
            draw_frame(raw.convert('RGB'),f,font=font).save(paths['keyframes']/(f['id']+'.png'))
    # Work files stay in a temporary directory; publish the final MP4 only on success.
    with tempfile.TemporaryDirectory(prefix='.render-',dir=root) as work:
        work=Path(work);silent=work/'silent.mp4';size=width*height*3
        with (work/'ffmpeg.log').open('wb') as error:
            decoder=subprocess.Popen([ff,'-v','error','-i',str(video),'-an','-vsync','0','-f','rawvideo','-pix_fmt','rgb24','pipe:1'],stdout=subprocess.PIPE,stderr=error)
            encoder=subprocess.Popen([ff,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{height}',
                '-r',f'{numerator}/{denominator}','-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','20',
                '-pix_fmt','yuv420p' if width%2==0 and height%2==0 else 'yuv444p',str(silent)],stdin=subprocess.PIPE,stderr=error)
            try:
                for segment in segments:
                    for index in range(segment['source_frame_start'],segment['source_frame_end_exclusive']):
                        raw=_read_exact(decoder.stdout,size)
                        if not raw:raise ValueError('Source frame count differs from metadata')
                        eligible=[f for f in approved if index in tracks[f['id']]]
                        if eligible:
                            f=min(eligible,key=lambda f:abs(index/fps*1000-f['source_ms']))
                            raw=draw_frame(Image.frombytes('RGB',(width,height),raw),f,tracks[f['id']][index],font).tobytes()
                        for _ in range(round(1/segment['speed'])):encoder.stdin.write(raw)
                if decoder.stdout.read(1):raise ValueError('Source has more frames than metadata')
                encoder.stdin.close()
                if encoder.wait()!=0 or decoder.wait()!=0:raise RuntimeError('Video encoding failed')
            finally:
                decoder.stdout.close()
                if not encoder.stdin.closed:encoder.stdin.close()
                for process in (decoder,encoder):
                    if process.poll() is None:process.kill();process.wait()
        has_audio=any(s['codec_type']=='audio' for s in info['streams'])
        final=work/'highlights.mp4';duration=segments[-1]['output_frame_end_exclusive']/fps
        if has_audio:
            filters=['[1:a]asplit='+str(len(segments))+''.join(f'[a{i}]' for i in range(len(segments)))];labels=[]
            for i,s in enumerate(segments):
                begin=s['source_frame_start']/fps;length=(s['source_frame_end_exclusive']-s['source_frame_start'])/fps
                line=f'[a{i}]atrim=start={begin}:duration={length},asetpts=PTS-STARTPTS'
                if s['speed']==.25:line+=',atempo=0.5,atempo=0.5'
                target=(s['output_frame_end_exclusive']-s['output_frame_start'])/fps
                filters.append(line+f',apad,atrim=duration={target}[s{i}]');labels.append(f'[s{i}]')
            filters.append(''.join(labels)+f'concat=n={len(segments)}:v=0:a=1[aout]')
            cmd=[ff,'-v','error','-y','-i',str(silent),'-i',str(video),'-filter_complex',';'.join(filters),'-map','0:v','-map','[aout]','-c:v','copy','-c:a','aac','-b:a','160k','-t',str(duration),'-movflags','+faststart',str(final)]
        else:cmd=[ff,'-v','error','-y','-i',str(silent),'-c:v','copy','-an','-movflags','+faststart',str(final)]
        subprocess.run(cmd,check=True,capture_output=True)
        final.replace(paths['video'])
    sample=frames[0]['players'];roster=[{'id':p['id'],'name':p.get('name',p['label']),'team':p['team'],'jersey':p.get('jersey')} for p in sample]
    result={'schema_version':'highlights-v2','status':'rendered' if len(approved)==len(frames) else 'needs_attention',
        'coordinate_space':'normalized_source_image_top_left','source':metadata,'roster':roster,
        'video':{'file':'highlights.mp4','width':width,'height':height,'fps':fps,'fps_ratio':f'{numerator}/{denominator}',
            'duration_ms':round(duration*1000),'segments':segments,'freeze_frames_inserted':False,'slow_motion_speed':.25,
            'frame_repetition_for_slow_motion':4,'original_resolution_preserved':True,'original_audio_preserved':has_audio},
        'event_style_registry':{key:{'label':value[0],'color':value[1],'symbol_id':key} for key,value in EVENT_STYLES.items()},
        'keyframes':frames,'events':[dict(f['event'],keyframe_id=f['id'],source_ms=f['source_ms'],output_time_ms=f['output_time_ms'],output_start_ms=f['output_start_ms'],output_end_ms=f['output_end_ms']) for f in frames],
        'tracking_samples':[{'keyframe_id':fid,'source_ms':round(index/fps*1000),'output_time_ms':map_time(index/fps*1000,segments,fps),'markers':markers} for fid,per in tracks.items() for index,markers in sorted(per.items())],
        'blocked_frames':[f['id'] for f in frames if f not in approved]}
    paths['json'].write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return {'video':'highlights.mp4','results':'results.json','keyframe_images':['keyframes/'+f['id']+'.png' for f in approved]}
