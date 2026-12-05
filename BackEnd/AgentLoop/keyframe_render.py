"""Original-size highlights: foot rings, names, stable icons and supported arrows."""
import base64
import html
import math
import os
from pathlib import Path

RENDER_PROMPT = '''渲染目标是完整精彩回合成片，不是信息卡或静止截图幻灯片。
保留原视频全部画面帧、原尺寸和原构图，不缩放进边框，不加侧栏、解释面板、标题、字幕说明或图例。
只突出当前事件的关键人物（通常2至4人）：明显的脚下椭圆圈、人物编号/姓名、统一动作图标及必要方向箭头。
禁止人物矩形框；姓名标签要靠近对应人物且避免重叠。身体可见但脚部遮挡/离地时foot_xy=null，仍可给可靠body_xy以显示姓名；身体也不可靠时两者null，不猜位置。
人物、事件和动作主体对应是核心；位置只需大致正确。同一个人始终使用同一A/D编号，同类事件始终使用相同icon_id。
图标只从ball/pass/screen/cut/defend/shot/recover/fall/score/space/unknown选择。防守者跟随切入仍标defend；出手后倒地标fall；尚未确认命中不能标score。
箭头只能表示有依据的传球、移动或出手方向，不能伪造篮球飞行轨迹；向篮筐的箭头终点须是画面中的篮筐，不是猜测的屏幕边缘。
关键帧前后各500毫秒采用0.25倍连续慢放，合并相邻区间；其他部分正常速度。禁止插入静止停顿、重复播放回合或只让标记闪现。
标记前后短时延续由代码跟随局部画面移动；镜头切换、遮挡或跟随失败时停止，不把单帧坐标盲目固定在连续视频上。
输出event与visualization的结构化渲染计划，不写可执行渲染代码。代码负责实际慢放、固定图标绘制和原片/成片时间映射。
最终文件为输出目录内highlights.mp4、results.json、keyframes/<帧ID>.png；JSON保留十人信息、关键事件、近似位置、统一图标定义、source_ms、output_time_ms及慢放segments。
判罚、助攻、盖帽、篮板和最终得分只有依据足够时才确认；不能为了画面好看编造事实。
'''

EVENT_STYLES = {
    'fall': ('倒地/起身', '#fb923c', 'M2 14 H16 M4 4 L9 9 L14 5 M9 9 L6 14'),
    'shot': ('出手', '#fbbf24', 'M2 16 L16 2 M8 2 H16 V10'),
    'pass': ('传球', '#a78bfa', 'M1 9 H17 M11 3 L17 9 L11 15'),
    'screen': ('掩护', '#22d3ee', 'M5 2 V16 M13 2 V16 M2 9 H16'),
    'cut': ('突破/横移', '#34d399', 'M2 16 V9 H15 M9 3 L15 9 L9 15'),
    'defend': ('防守', '#fb7185', 'M2 3 H16 V9 L9 17 L2 9 Z'),
    'ball': ('持球', '#fbbf24', 'M9 1 L17 9 L9 17 L1 9 Z M1 9 H17 M9 1 V17'),
    'recover': ('球权延续', '#fb923c', 'M15 5 A7 7 0 1 0 15 13 M15 1 V5 H11'),
    'score': ('得分确认', '#4ade80', 'M2 9 L7 15 L16 2'),
    'space': ('无球接应', '#93c5fd', 'M2 9 H16 M9 2 V16'),
    'unknown': ('动作未知', '#94a3b8', 'M5 5 Q5 1 9 1 Q16 1 13 7 L9 10 V12 M9 15 V17'),
}


def event_for(player, state):
    action = player['action']
    if any(word in action for word in ('倒地', '坐起', '失去平衡')):
        return 'fall'
    if player['id'] == state.get('shooter_id') and any(word in action for word in ('出手', '投篮', '终结', '举球')):
        return 'shot'
    if any(word in action for word in ('不可见', '无法', '未知')):
        return 'unknown'
    if player['team'] == 'defense':
        return 'defend'
    if any(word in action for word in ('传球', '分球', '交球')):
        return 'pass'
    if any(word in action for word in ('重新控制', '重新控球', '保护球', '抢回')):
        return 'recover'
    if '掩护' in action:
        return 'screen'
    if any(word in action for word in ('切入', '顺下', '突破', '横移')):
        return 'cut'
    if player['id'] == state.get('ball_handler_id'):
        return 'ball'
    return 'space'


def normalize_frame(frame):
    """New Claude plans are preferred; old analyses keep a conservative fallback."""
    import copy
    frame = copy.deepcopy(frame)
    players = {p['id']:p for p in frame['players']}
    state = frame['state']
    plan = frame.setdefault('visualization', {})
    if 'focus_markers' not in plan:
        actor = state.get('shooter_id') or state.get('ball_handler_id')
        selected = [players[actor]] if actor else []
        selected += [p for p in frame['players'] if p not in selected and event_for(p,state) in {'screen','fall','recover'}][:2]
        anchor = players.get(actor,{}).get('frame_xy')
        defenders = [p for p in frame['players'] if p['team']=='defense' and p['frame_xy'] is not None]
        if anchor:
            defenders.sort(key=lambda p:sum((a-b)**2 for a,b in zip(anchor,p['frame_xy'])))
        selected += defenders[:max(0,4-len(selected))] if anchor else []
        if not selected:
            selected = [p for p in frame['players'] if p['frame_xy'] is not None][:3]
        plan['focus_markers'] = [{'player_id':p['id'],'foot_xy':p['frame_xy'],
            'body_xy':[p['frame_xy'][0],max(0,p['frame_xy'][1]-.15)] if p['frame_xy'] is not None else None,
            'icon_id':event_for(p,state),'action':p['action'],'position_source':p['position_source']} for p in selected[:4]]
    plan.setdefault('arrows', [])
    if not plan['arrows']:
        plan['arrows'] = [{'from_xy':m['foot_xy'],'to_xy':players[m['player_id']]['move_to_xy'],'kind':'movement'}
            for m in plan['focus_markers'] if m['foot_xy'] is not None and players[m['player_id']]['move_to_xy'] is not None]
    plan['extension_source_ms'] = 500
    plan['arrow_semantics'] = 'schematic direction, not measured trajectory'
    plan['image'] = 'keyframes/'+frame['id']+'.png'
    actor = state.get('shooter_id') or state.get('ball_handler_id') or (plan['focus_markers'][0]['player_id'] if plan['focus_markers'] else None)
    frame.setdefault('event', {'type':event_for(players[actor],state) if actor else 'unknown',
        'primary_actor_id':actor,'actor_ids':[m['player_id'] for m in plan['focus_markers']], 'outcome':None})
    frame['event'].setdefault('id','ev-'+frame['id'])
    frame.setdefault('title',state['summary'])
    return frame


def overlay_layout(frame, width, height, markers=None):
    """Shared SVG/PNG/video placement in the full, unscaled original picture."""
    scale = min(width/1920,height/1080)
    occupied, items = [], []
    players = {p['id']:p for p in frame['players']}
    for marker in markers if markers is not None else frame['visualization']['focus_markers']:
        body, foot = marker['body_xy'], marker['foot_xy']
        if body is None:
            continue
        person = players[marker['player_id']]
        label = person['id']+' '+person.get('name',person.get('label',person['id'])).split('（',1)[0]
        bx,by = body[0]*width,body[1]*height
        text_units = sum(1 if ord(c)>255 else .58 for c in label)
        tw = min(width-24*scale,(text_units*34+64)*scale)
        lx=max(12*scale,min(width-tw-12*scale,bx-tw/2))
        ly=max(12*scale,min(height-74*scale,by-160*scale))
        candidates=[(lx,ly),(lx,max(12*scale,ly-78*scale)),(lx,max(12*scale,ly-156*scale)),
            (min(width-tw-12*scale,lx+200*scale),ly),(max(12*scale,lx-200*scale),ly),(lx,min(height-74*scale,by+40*scale))]
        for x,y in candidates:
            if not any(x<r[2]+8*scale and x+tw+8*scale>r[0] and y<r[3]+8*scale and y+70*scale>r[1] for r in occupied):
                lx,ly=x,y;break
        occupied.append((lx,ly,lx+tw,ly+62*scale))
        items.append({'marker':marker,'label':label,'body':(bx,by),'foot':(foot[0]*width,foot[1]*height) if foot else None,
            'rect':(lx,ly,lx+tw,ly+62*scale),'color':'#38bdf8' if person['team']=='offense' else '#fb7185'})
    return scale,items


def render_frame(frame, image_path, target):
    """SVG inspection asset: same-size source with highlights only, no panels."""
    from PIL import Image
    frame=normalize_frame(frame)
    with Image.open(image_path) as image:
        width,height=image.size
        mime=Image.MIME.get(image.format,'image/jpeg')
    scale,items=overlay_layout(frame,width,height)
    esc=lambda value:html.escape(str(value),quote=True)
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">','<defs>',
        '<marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto"><path d="M0 0 L0 6 L8 3 Z" fill="#fbbf24"/></marker>']
    for key,(_,_,path) in EVENT_STYLES.items():
        svg.append(f'<symbol id="event-{key}" viewBox="0 0 18 18"><path d="{path}" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></symbol>')
    encoded=base64.b64encode(Path(image_path).read_bytes()).decode()
    svg += ['</defs>',f'<image width="{width}" height="{height}" href="data:{mime};base64,{encoded}"/>','<g font-family="Noto Sans CJK SC, PingFang SC, sans-serif">']
    for arrow in frame['visualization']['arrows']:
        x,y=arrow['from_xy'];tx,ty=arrow['to_xy']
        svg.append(f'<line data-kind="{esc(arrow["kind"])}" x1="{x*width}" y1="{y*height}" x2="{tx*width}" y2="{ty*height}" stroke="#fbbf24" stroke-width="{7*scale}" stroke-dasharray="{15*scale} {11*scale}" marker-end="url(#arrow)"/>')
    for item in items:
        marker=item['marker'];color=item['color'];bx,by=item['body'];lx,ly,rx,ry=item['rect']
        if item['foot']:
            x,y=item['foot']
            for rad,stroke in ((57,'white'),(63,color)):
                svg.append(f'<ellipse data-player="{esc(marker["player_id"])}" data-kind="foot-ring" cx="{x}" cy="{y}" rx="{rad*scale}" ry="{(18 if rad==57 else 24)*scale}" fill="none" stroke="{stroke}" stroke-width="{(4 if rad==57 else 6)*scale}"/>')
        svg += [f'<line x1="{(lx+rx)/2}" y1="{ry}" x2="{bx}" y2="{by}" stroke="{color}" stroke-width="{5*scale}"/>',
            f'<circle cx="{bx}" cy="{by}" r="{7*scale}" fill="{color}" stroke="white"/>',
            f'<rect x="{lx}" y="{ly}" width="{rx-lx}" height="{ry-ly}" rx="{12*scale}" fill="#070c14" fill-opacity="0.86"/>',
            f'<use data-event="{marker["icon_id"]}" href="#event-{marker["icon_id"]}" x="{lx+12*scale}" y="{ly+17*scale}" width="{30*scale}" height="{30*scale}" color="{EVENT_STYLES[marker["icon_id"]][1]}"/>',
            f'<text x="{lx+52*scale}" y="{ly+43*scale}" font-size="{34*scale}" fill="{color}">{esc(item["label"])}</text>']
    svg.append('</g></svg>')
    target=Path(target);target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text('\n'.join(svg),encoding='utf-8')
    return target


def load_font(size):
    from PIL import ImageFont
    candidates=[os.environ.get('AGENTLOOP_FONT'),'/System/Library/Fonts/STHeiti Medium.ttc',
        '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc','/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc']
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return ImageFont.truetype(candidate,size)
    raise FileNotFoundError('Chinese labels need a CJK font; configure AGENTLOOP_FONT with a readable .ttf/.ttc path')


def draw_icon(draw,x,y,key,size):
    color=EVENT_STYLES[key][1];s=size;line=max(1,round(s/8))
    if key in ('pass','cut','shot'):
        draw.line((x,y+s/2,x+s,y+s/2),fill=color,width=line)
        draw.line((x+s*.65,y+s*.15,x+s,y+s/2,x+s*.65,y+s*.85),fill=color,width=line)
    elif key=='screen':
        for a in (.25,.75):draw.line((x+s*a,y,x+s*a,y+s),fill=color,width=line)
    elif key=='defend':
        draw.line([(x,y),(x+s,y),(x+s,y+s*.55),(x+s/2,y+s),(x,y+s*.55),(x,y)],fill=color,width=line)
    elif key=='ball':
        draw.ellipse((x,y,x+s,y+s),outline=color,width=line)
        draw.line((x,y+s/2,x+s,y+s/2),fill=color,width=line)
        draw.line((x+s/2,y,x+s/2,y+s),fill=color,width=line)
    elif key=='recover':
        draw.arc((x,y,x+s,y+s),30,315,fill=color,width=line)
        draw.polygon([(x+s,y),(x+s*.65,y),(x+s,y+s*.35)],fill=color)
    elif key=='fall':draw.line((x,y+s,x+s,y+s,x+s*.5,y+s*.45,x+s*.15,y+s*.2),fill=color,width=line)
    elif key=='score':draw.line((x,y+s*.5,x+s*.4,y+s,x+s,y),fill=color,width=line)
    elif key=='space':draw.line((x,y+s/2,x+s,y+s/2),fill=color,width=line)
    else:draw.text((x,y),'?',fill=color)


def draw_frame(raw,frame,markers=None,font=None):
    from PIL import Image,ImageDraw
    width,height=raw.size;scale,items=overlay_layout(frame,width,height,markers)
    font=font or load_font(max(10,round(34*scale)))
    layer=Image.new('RGBA',raw.size,(0,0,0,0));draw=ImageDraw.Draw(layer)
    for a in frame['visualization']['arrows']:
        x,y=a['from_xy'][0]*width,a['from_xy'][1]*height
        tx,ty=a['to_xy'][0]*width,a['to_xy'][1]*height
        dx,dy=tx-x,ty-y;dist=math.hypot(dx,dy)
        if dist<1:continue
        for step in range(0,math.ceil(dist),max(1,round(26*scale))):
            end=min(step+15*scale,dist)
            draw.line((x+dx*step/dist,y+dy*step/dist,x+dx*end/dist,y+dy*end/dist),fill='#fbbf24',width=max(1,round(7*scale)))
        ux,uy=dx/dist,dy/dist
        draw.polygon([(tx,ty),(tx-ux*23*scale-uy*11*scale,ty-uy*23*scale+ux*11*scale),
            (tx-ux*23*scale+uy*11*scale,ty-uy*23*scale-ux*11*scale)],fill='#fbbf24')
    for item in items:
        marker=item['marker'];color=item['color'];bx,by=item['body'];lx,ly,rx,ry=item['rect']
        if item['foot']:
            x,y=item['foot'];rgb=tuple(int(color[k:k+2],16) for k in (1,3,5))
            draw.ellipse((x-57*scale,y-18*scale,x+57*scale,y+18*scale),fill=rgb+(65,),outline='white',width=max(1,round(4*scale)))
            draw.ellipse((x-63*scale,y-24*scale,x+63*scale,y+24*scale),outline=color,width=max(1,round(6*scale)))
        draw.line(((lx+rx)/2,ry,bx,by),fill=color,width=max(1,round(5*scale)))
        draw.ellipse((bx-7*scale,by-7*scale,bx+7*scale,by+7*scale),fill=color,outline='white')
        draw.rounded_rectangle(item['rect'],radius=12*scale,fill=(7,12,20,220))
        draw_icon(draw,lx+12*scale,ly+17*scale,marker['icon_id'],30*scale)
        draw.text((lx+52*scale,ly+10*scale),item['label'],font=font,fill=color)
    return Image.alpha_composite(raw.convert('RGBA'),layer).convert('RGB')
