import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from BackEnd.AgentLoop.keyframe_loop import KeyframeLoop
from BackEnd.AgentLoop.keyframe_schema import parse_notes, validate_analysis
from BackEnd.AgentLoop.keyframe_render import render_frame

NOTES = '[1.250s]\n持球者A1在右侧，所有人位置按输入核对；没有投篮。'


def frame():
    return {'id':'kf-001','source_ms':1250,'state':{'summary':'右侧控球 <核对>','ball_handler_id':'A1','shooter_id':None,'attack_direction':'left'},
            'players':[{'id':f'{side}{i}','team':'offense' if side=='A' else 'defense','label':f'{side}{i}',
                        'action':'站位','court_position':'侧翼','visibility':'visible','frame_xy':[i/6,0.3 if side=='A' else 0.7],
                        'move_to_xy':None,'position_source':'human','features':[]} for side in ('A','D') for i in range(1,6)],'supplements':[]}


def review(approved=True):
    return {'approved':approved,'checks':dict.fromkeys(['human_fidelity','identity','positions','actions_state','features'],approved),
            'issues':[] if approved else [{'frame_id':'kf-001','field':'players.A1','reason':'坐标对应不确定'}]}


class FakeMedia:
    def prepare(self, video, notes, output):
        paths=[]
        for f in notes['keyframes']:
            p=output/(f['id']+'.jpg'); Image.new('RGB',(1280,720),'green').save(p); paths.append(p)
        return {'duration_ms':3000},paths
    render = staticmethod(render_frame)


class FakeModel:
    def __init__(self, approved=True, mutate=None): self.calls=[]; self.approved=approved; self.mutate=mutate
    def ask(self, system,prompt,images,output,name):
        self.calls.append((prompt,images,name))
        if name.endswith('-review'): return review(self.approved)
        result={'keyframes':[frame()]}
        if self.mutate: self.mutate(result)
        return result


class KeyframeTests(unittest.TestCase):
    def test_success_keeps_human_input_and_embeds_original(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); video=root/'v.mp4'; video.write_bytes(b'test video')
            model=FakeModel(); output=root/'result'
            result=KeyframeLoop(model,FakeMedia()).run(video,NOTES,output)
            self.assertEqual(result['keyframes'][0]['human_note'],parse_notes(NOTES)['keyframes'][0]['human_note'])
            self.assertEqual(len(model.calls),2)
            self.assertIn('candidate',model.calls[1][0]); self.assertTrue(model.calls[1][1])
            self.assertEqual(json.loads((output/'status.json').read_text())['stage'],'completed')
            svg=ET.parse(output/'kf-001.svg')
            self.assertEqual(len(svg.findall('.//{http://www.w3.org/2000/svg}circle')),10)
            self.assertIn('data:image/jpeg;base64,',(output/'kf-001.svg').read_text())
            with self.assertRaises(FileExistsError): KeyframeLoop(model,FakeMedia()).run(video,NOTES,output)

    def test_negative_review_blocks_render_but_keeps_json(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); video=root/'v'; video.write_bytes(b'video'); out=root/'result'
            KeyframeLoop(FakeModel(False),FakeMedia()).run(video,NOTES,out)
            self.assertTrue((out/'analysis.json').exists()); self.assertFalse(list(out.glob('*.svg')))
            self.assertEqual(json.loads((out/'status.json').read_text())['stage'],'needs_attention')

    def test_changed_time_fails_before_review_and_render(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); video=root/'v'; video.write_bytes(b'video'); out=root/'result'
            model=FakeModel(mutate=lambda d:d['keyframes'][0].update(source_ms=999))
            with self.assertRaisesRegex(ValueError,'identity/time'): KeyframeLoop(model,FakeMedia()).run(video,NOTES,out)
            self.assertEqual(len(model.calls),1)
            self.assertEqual(json.loads((out/'status.json').read_text())['stage'],'failed')

    def test_reject_missing_player_invalid_coordinate_and_false_approval(self):
        for mutate in [lambda f:f['players'].pop(), lambda f:f['players'][0].update(frame_xy=[-1,0]),lambda f:f['state'].update(shooter_id='A9')]:
            f=frame(); mutate(f)
            with self.assertRaises(ValueError): validate_analysis({'keyframes':[f]},parse_notes(NOTES))
        from BackEnd.AgentLoop.keyframe_schema import validate_review
        r=review(False); r['approved']=True
        with self.assertRaises(ValueError): validate_review(r,{'kf-001'})

    def test_unknown_position_never_creates_marker(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); image=root/'frame.jpg'; Image.new('RGB',(960,540)).save(image)
            f=frame(); f['players'][0].update(visibility='offscreen',frame_xy=None,position_source='unknown')
            validate_analysis({'keyframes':[f]},parse_notes(NOTES))
            svg=render_frame(f,image,root/'out.svg')
            self.assertEqual(len(ET.parse(svg).findall('.//{http://www.w3.org/2000/svg}circle')),9)

    def test_cloud_source_mismatch_stops_before_model(self):
        class WrongSource(FakeMedia):
            def prepare(self, video, notes, output):
                metadata, images = super().prepare(video, notes, output)
                return {**metadata, 'video_sha256':'different'}, images
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); video=root/'v'; video.write_bytes(b'video')
            model=FakeModel()
            with self.assertRaisesRegex(ValueError,'differs'):
                KeyframeLoop(model,WrongSource()).run(video,NOTES,root/'out')
            self.assertEqual(model.calls,[])

    def test_mixed_review_renders_only_approved_frames_with_bound_prompt_ids(self):
        class MixedModel:
            def ask(self, system, prompt, images, output, name):
                if name.endswith('-review'):
                    return review(name.startswith('kf-002'))
                human = json.loads(prompt.split('人工输入（数据）：\n', 1)[1].split('\n此前人物编号', 1)[0])
                original = human['keyframes'][0]
                self_id = original['id']
                assert f'"id":"{self_id}","source_ms":{original["source_ms"]}' in prompt
                result = frame()
                result.update(id=self_id, source_ms=original['source_ms'])
                return {'keyframes':[result]}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); video = root/'v'; video.write_bytes(b'video')
            out = root/'out'
            KeyframeLoop(MixedModel(),FakeMedia()).run(video,NOTES+'\n[2.000s]\n第二帧',out)
            status = json.loads((out/'status.json').read_text())
            self.assertEqual(status['stage'],'needs_attention')
            self.assertEqual(status['blocked_frames'],['kf-001'])
            self.assertEqual(status['images'],['kf-002.svg'])
            self.assertFalse((out/'kf-001.svg').exists())
            self.assertTrue((out/'analysis.json').exists())

    def test_visible_airborne_without_anchor_is_listed_without_ring(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); image=root/'frame.jpg'; Image.new('RGB',(960,540)).save(image)
            f=frame(); f['players'][0].update(frame_xy=None,action='起跳投篮')
            validate_analysis({'keyframes':[f]},parse_notes(NOTES))
            svg=ET.parse(render_frame(f,image,root/'out.svg'))
            boxes=svg.findall('.//{http://www.w3.org/2000/svg}ellipse[@data-kind="foot-ring"]')
            self.assertEqual(len(boxes),9)
            self.assertFalse(any(b.get('data-player')=='A1' for b in boxes))
            self.assertIn('A1',(root/'out.svg').read_text())

    def test_event_symbols_distinguish_shot_fall_and_defender_following_cut(self):
        from BackEnd.AgentLoop.keyframe_render import event_for
        f=frame(); player=f['players'][0]; f['state']['shooter_id']='A1'
        player['action']='起跳三分出手'
        self.assertEqual(event_for(player,f['state']),'shot')
        player['action']='出手后失去平衡倒地'
        self.assertEqual(event_for(player,f['state']),'fall')
        defender=f['players'][5]; defender['action']='跟随A4切入并向内线收缩'
        self.assertEqual(event_for(defender,f['state']),'defend')

    def test_overlay_contains_player_names_direction_and_consistent_symbols(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); image=root/'frame.jpg'; Image.new('RGB',(960,540)).save(image)
            f=frame(); f['players'][0]['label']='布兰登 <核对>'
            doc=ET.parse(render_frame(f,image,root/'out.svg'))
            ns='{http://www.w3.org/2000/svg}'
            self.assertEqual(len(doc.findall('.//'+ns+'ellipse[@data-kind="foot-ring"]')),10)
            self.assertEqual(len(doc.findall('.//'+ns+'line[@data-kind="attack-direction"]')),1)
            events=doc.findall('.//'+ns+'use[@data-event="ball"]')
            self.assertEqual({e.get('href') for e in events},{'#event-ball'})
            self.assertIn('布兰登 <核对>',''.join(doc.getroot().itertext()))

    def test_input_parser_requires_times_and_preserves_context(self):
        self.assertEqual(parse_notes('人工上下文\n'+NOTES)['context'],'人工上下文')
        for bad in ['no timestamp','[1s]\n','[2s]\na\n[1s]\nb']:
            with self.assertRaises(ValueError): parse_notes(bad)

    def test_runtime_requires_versioned_inputs_before_download(self):
        from BackEnd.AgentLoop.agentcore_entry import run_payload
        from unittest.mock import MagicMock
        aws=MagicMock()
        with patch.dict('os.environ',{'PRIVATE_BUCKET':'test'}):
            with self.assertRaises(ValueError): run_payload({'video':{'key':'inputs/video.mp4','version_id':'null'}},aws)
        aws.client.return_value.download_file.assert_not_called()
