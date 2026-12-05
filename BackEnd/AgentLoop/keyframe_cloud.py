"""Cloud extraction/rendering for CLI smoke runs, using managed AgentCore sessions."""
import json
import re
import zipfile
from pathlib import Path
from uuid import uuid4


class CloudMedia:
    def __init__(self, aws, bucket, source_ref=None):
        self.s3 = aws.client('s3')
        self.agent = aws.client('bedrock-agentcore')
        self.bucket = bucket
        self.prefix = 'keyframe-runs/' + uuid4().hex
        self.session_id = None
        self.source_ref = source_ref

    def _url(self, method, key, version=None):
        params = {'Bucket':self.bucket,'Key':key}
        if version:
            params['VersionId'] = version
        return self.s3.generate_presigned_url(method,Params=params,ExpiresIn=1800)

    def _execute(self, code):
        response = self.agent.invoke_code_interpreter(codeInterpreterIdentifier='aws.codeinterpreter.v1',sessionId=self.session_id,name='executeCode',arguments={'language':'python','code':code})
        results = [event['result'] for event in response['stream'] if 'result' in event]
        if not results or any(r.get('isError') or r.get('structuredContent',{}).get('exitCode',0) != 0 for r in results):
            # Remote exceptions may contain signed URLs; never persist or display those.
            detail = json.dumps(results,ensure_ascii=False)
            detail = re.sub(r'https?://[^\s\"\']+', '[signed URL removed]', detail)
            raise RuntimeError('AgentCore media operation failed: ' + detail[:4000])
        return results

    def prepare(self, video, notes, output):
        source_key = self.prefix+'/source.mp4'
        (output/'cloud-context.json').write_text(json.dumps({'bucket':self.bucket,'prefix':self.prefix}))
        if self.source_ref:
            source_key = self.source_ref['key']
        else:
            self.s3.upload_file(str(video),self.bucket,source_key)
        self.session_id = self.agent.start_code_interpreter_session(codeInterpreterIdentifier='aws.codeinterpreter.v1',name='human-keyframes',sessionTimeoutSeconds=1800)['sessionId']
        archive_key = self.prefix+'/frames.zip'
        code = '''import cv2, requests, json, zipfile, hashlib, subprocess, imageio_ffmpeg
from pathlib import Path
root=Path('/tmp/keyframes'); root.mkdir(exist_ok=True)
r=requests.get(SOURCE_URL,timeout=120); r.raise_for_status(); (root/'source.mp4').write_bytes(r.content)
cap=cv2.VideoCapture(str(root/'source.mp4'))
fps=cap.get(cv2.CAP_PROP_FPS); count=cap.get(cv2.CAP_PROP_FRAME_COUNT)
if not fps or not count: raise ValueError('Unreadable video')
duration=round(count/fps*1000)
for item in FRAMES:
 if item['source_ms'] >= duration: raise ValueError('Time outside video')
 subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-ss',str(item['source_ms']/1000),'-i',str(root/'source.mp4'),'-frames:v','1','-q:v','2',str(root/(item['id']+'.jpg'))],check=True,capture_output=True)
 if not (root/(item['id']+'.jpg')).exists(): raise ValueError('Frame unavailable')
cap.release()
(root/'source.json').write_text(json.dumps({'duration_ms':duration,'execution':'AWS AgentCore Code Interpreter','video_sha256':hashlib.sha256((root/'source.mp4').read_bytes()).hexdigest()}))
with zipfile.ZipFile(root/'frames.zip','w',zipfile.ZIP_DEFLATED) as archive:
 archive.write(root/'source.json','source.json')
 for item in FRAMES: archive.write(root/(item['id']+'.jpg'),item['id']+'.jpg')
with (root/'frames.zip').open('rb') as body:
 r=requests.put(OUTPUT_URL,data=body,timeout=120); r.raise_for_status()
'''.replace('SOURCE_URL',repr(self._url('get_object',source_key,self.source_ref['version_id'] if self.source_ref else None))).replace('OUTPUT_URL',repr(self._url('put_object',archive_key))).replace('FRAMES',repr([{'id':f['id'],'source_ms':f['source_ms']} for f in notes['keyframes']]))
        self._execute(code)
        archive = output/'frames.zip'
        self.s3.download_file(self.bucket,archive_key,str(archive))
        # Only extract expected, safe member names.
        with zipfile.ZipFile(archive) as bundle:
            metadata = json.loads(bundle.read('source.json'))
            images = []
            for frame in notes['keyframes']:
                image = output/(frame['id']+'.jpg')
                image.write_bytes(bundle.read(image.name)); images.append(image)
        return metadata, images

    def render(self, frame, image, target):
        renderer = Path(__file__).with_name('keyframe_render.py').read_text()
        key = self.prefix+'/'+target.name
        # Same renderer as the runtime; original extracted frame remains in the cloud session.
        self._execute(renderer + '\nimport json, requests\n'
            + 'frame=json.loads('+repr(json.dumps(frame,ensure_ascii=False))+')\n'
            + "target=Path('/tmp/keyframes/')/"+repr(target.name)+'\n'
            + "render_frame(frame,Path('/tmp/keyframes/')/"+repr(image.name)+',target)\n'
            + 'with target.open("rb") as body:\n r=requests.put('+repr(self._url('put_object',key))+',data=body,timeout=120); r.raise_for_status()\n')
        self.s3.download_file(self.bucket,key,str(target))
        return target

    def upload_evidence(self, output):
        for path in Path(output).iterdir():
            if path.is_file() and path.suffix in {'.json','.txt','.svg'}:
                self.s3.upload_file(str(path),self.bucket,self.prefix+'/'+path.name)

    def close(self):
        if self.session_id:
            self.agent.stop_code_interpreter_session(codeInterpreterIdentifier='aws.codeinterpreter.v1',sessionId=self.session_id)
