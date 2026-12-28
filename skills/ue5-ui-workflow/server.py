"""Local, bounded MCP stdio tools for one Unreal project. No socket or generic eval."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from concepts import concepts
from theme import read
from compare import compare

SIZES = ('1280x720', '1600x900', '1920x1080', '1920x1200', '2560x1080', '3840x2160')
RESOLUTION = {'type': 'string', 'enum': list(SIZES)}


def tool(name, description, **props):
    return {'name': name, 'description': description, 'inputSchema': {
        'type': 'object', 'properties': props, 'required': list(props), 'additionalProperties': False}}


TOOLS = [
    tool('ui_status', 'Check project UI wiring on disk and list private briefs and review runs.'),
    tool('ui_concepts', 'Write three versioned local HTML studies for a comparison, menu or panel.',
         screen={'type': 'string', 'pattern': '^[a-z][a-z0-9_-]{0,49}$'}),
    tool('ui_capture', 'Launch the Unreal UI review in a separate process. Close game and editor first.',
         resolution=RESOLUTION),
    tool('ui_compare', 'Compare the latest completed capture set to the project baseline.',
         resolution=RESOLUTION),
]


def runs(root, size):
    return sorted((root/'Saved'/'UIReview'/size).glob('*/review.log'), key=lambda p: p.stat().st_mtime)


def call(root, name, args):
    spec = next((t for t in TOOLS if t['name'] == name), None)
    if not spec or set(args) != set(spec['inputSchema']['required']):
        raise ValueError('Unknown tool or unexpected arguments')
    if name == 'ui_status':
        project, = root.glob('*.uproject')
        data = json.loads(project.read_text(encoding='utf-8-sig'))
        return dict(project=project.name, engine=data['EngineAssociation'],
                    common_ui=any(p['Name']=='CommonUI' and p.get('Enabled') for p in data['Plugins']),
                    viewport='CommonGameViewportClient' in (root/'Config/DefaultEngine.ini').read_text(),
                    theme=read(root/'UI/theme.json'),
                    materials=[str(p.relative_to(root)) for p in (root/'Content').rglob('M_UI_*.uasset')],
                    briefs=sorted(p.stem for p in (root/'UI/screens').glob('*.json')),
                    latest={s: str(logs[-1].parent) for s in SIZES if (logs := runs(root,s))})
    if name == 'ui_concepts':
        return str(concepts(root, args['screen']))
    size = args['resolution']
    if size not in SIZES:
        raise ValueError('Unknown resolution')
    if name == 'ui_capture':
        w, h = size.split('x')
        ps = shutil.which('pwsh') or 'powershell.exe'
        proc = subprocess.run([ps, '-NoProfile', '-NonInteractive', '-File', str(root/'Tools/ReviewUI.ps1'),
                               '-Width', w, '-Height', h], cwd=root, capture_output=True, text=True, errors='replace')
        if proc.returncode or 'UI REVIEW PASS' not in proc.stdout:
            raise RuntimeError((proc.stdout + proc.stderr)[-2000:] or 'UE did not report a pass')
        return proc.stdout.strip()
    logs = runs(root,size)
    if not logs or 'UI REVIEW PASS' not in logs[-1].read_text(errors='replace'):
        raise ValueError('No passing latest review at this size')
    return compare(root/'UI/baselines'/size, logs[-1].parent)


def dispatch(root, req):
    if 'id' not in req:
        return
    reply = {'jsonrpc':'2.0', 'id':req['id']}
    method = req.get('method')
    params = req.get('params', {})
    if method == 'initialize':
        versions = ('2025-11-25','2025-06-18','2025-03-26','2024-11-05')
        version = params.get('protocolVersion')
        reply['result'] = {'protocolVersion':version if version in versions else versions[0],
                           'capabilities':{'tools':{}},'serverInfo':{'name':'unreal-ui','version':'1.0.0'}}
    elif method == 'ping':
        reply['result'] = {}
    elif method == 'tools/list':
        reply['result'] = {'tools':TOOLS}
    elif method == 'tools/call':
        try:
            result = call(root, params['name'], params.get('arguments', {}))
            reply['result'] = {'content':[{'type':'text','text':json.dumps(result, ensure_ascii=False)}]}
        except Exception as e:
            reply['result'] = {'isError':True,'content':[{'type':'text','text':str(e)}]}
    else:
        reply['error'] = {'code':-32601,'message':'Method not found'}
    return reply


if __name__ == '__main__':
    root = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path.cwd()
    for raw in sys.stdin.buffer:
        try:
            response = dispatch(root, json.loads(raw))
        except (ValueError, TypeError, AttributeError):
            response = {'jsonrpc':'2.0','id':None,'error':{'code':-32700,'message':'Invalid request'}}
        if response:
            print(json.dumps(response),flush=True)
