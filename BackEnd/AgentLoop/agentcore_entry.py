"""AgentCore entry: read versioned human input/video, verify, render, persist."""
import json
import os
import tempfile
from pathlib import Path
from uuid import uuid4
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from .keyframe_aws import Claude, session
from .keyframe_loop import KeyframeLoop

app = BedrockAgentCoreApp()


def run_payload(payload, aws=None):
    aws = aws or session(deployed=True)
    bucket = os.environ['PRIVATE_BUCKET']
    s3 = aws.client('s3')
    refs = {}
    for kind in ('video','notes'):
        ref = payload.get(kind,{})
        if not isinstance(ref.get('key'),str) or not ref['key'].startswith('inputs/') or not isinstance(ref.get('version_id'),str) or ref['version_id'] in ('','null'):
            raise ValueError('video/notes require inputs/ keys and immutable S3 version_id')
        refs[kind] = ref
    prefix = 'keyframe-runs/'+uuid4().hex
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        for kind, ref in refs.items():
            s3.download_file(bucket,ref['key'],str(root/kind),ExtraArgs={'VersionId':ref['version_id']})
        output = root/'output'
        try:
            KeyframeLoop(Claude(aws)).run(root/'video',(root/'notes').read_text(),output)
        finally:
            if output.exists():
                (output/'inputs.json').write_text(json.dumps(refs,indent=2))
                for path in output.iterdir():
                    if path.is_file():
                        s3.upload_file(str(path),bucket,prefix+'/'+path.name)
        status = json.loads((output/'status.json').read_text())
    return {'bucket':bucket,'prefix':prefix,**status}


@app.entrypoint
async def invoke(payload, context=None):
    # Async entry permits concurrent health checks while blocking media/SDK work runs in a thread.
    import asyncio
    return await asyncio.to_thread(run_payload,payload)


if __name__ == '__main__':
    app.run()
