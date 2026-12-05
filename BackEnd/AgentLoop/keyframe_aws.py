"""Bedrock Claude transport; persist request IDs and unedited responses."""
import json
from pathlib import Path
from botocore.config import Config

MODEL_ID = 'global.anthropic.claude-sonnet-4-6'
ACCOUNT_ID = '155405193922'
REGION = 'us-east-1'


def session(deployed=False):
    import boto3
    result = boto3.Session(region_name=REGION, **({} if deployed else {'profile_name':'nba'}))
    identity = result.client('sts',config=Config(connect_timeout=10,read_timeout=20,retries={'max_attempts':1})).get_caller_identity()
    if identity['Account'] != ACCOUNT_ID or (not deployed and '/NBAHackathonParticipantRole/' not in identity['Arn']):
        raise RuntimeError('Unexpected AWS account/role')
    return result


class Claude:
    def __init__(self, aws):
        self.client = aws.client('bedrock-runtime',config=Config(read_timeout=300,retries={'max_attempts':1}))

    def ask(self, system, prompt, images, output, name):
        try:
            return self._ask_once(system, prompt, images, output, name)
        except json.JSONDecodeError:
            # Preserve malformed raw evidence and obtain a new complete JSON object.
            return self._ask_once(system, prompt + '\n只返回一个完整JSON对象，不重复输出，不附加解释或第二个对象。',
                                  images, output, name + '-json-retry')

    def _ask_once(self, system, prompt, images, output, name):
        content = []
        for stamp, path in images:
            content.extend([{'text':f'source_ms={stamp}'},{'image':{'format':'jpeg','source':{'bytes':Path(path).read_bytes()}}}])
        content.append({'text':prompt})
        (output/(name+'-request.json')).write_text(json.dumps({'model_id':MODEL_ID,'system':system,'prompt':prompt,'source_ms':[t for t,_ in images]},ensure_ascii=False,indent=2))
        response = self.client.converse_stream(modelId=MODEL_ID,system=[{'text':system}],messages=[{'role':'user','content':content}],inferenceConfig={'temperature':0,'maxTokens':8192})
        record = {'request_id':response['ResponseMetadata']['RequestId'],'model_id':MODEL_ID}
        chunks = []
        try:
            for event in response['stream']:
                if 'contentBlockDelta' in event:
                    chunks.append(event['contentBlockDelta'].get('delta',{}).get('text',''))
                if 'messageStop' in event:
                    record['stop_reason'] = event['messageStop']['stopReason']
                if 'metadata' in event:
                    record.update(event['metadata'])
                if any(key.endswith('Exception') for key in event):
                    raise RuntimeError(str(event))
        finally:
            record['text'] = ''.join(chunks)
            (output/(name+'-response.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2))
        if record.get('stop_reason') != 'end_turn':
            raise ValueError('Claude response incomplete')
        text = record['text'].strip()
        if text.startswith('```'):
            text = text.split('\n',1)[1].rsplit('```',1)[0]
        return json.loads(text)
