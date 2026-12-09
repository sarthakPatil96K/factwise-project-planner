"""JSON-string API implementations for users, teams, boards and tasks."""
import json, uuid
from datetime import datetime, timezone
from storage import read_data, write_data, BASE_DIR
from user_base import UserBase
from team_base import TeamBase
from project_board_base import ProjectBoardBase

def _now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def _parse(req, required=()):
    if not isinstance(req, str): raise ValueError('Request must be a JSON string')
    try: p = json.loads(req)
    except (json.JSONDecodeError, TypeError) as e: raise ValueError('Invalid JSON request') from e
    if not isinstance(p, dict): raise ValueError('Request JSON must be an object')
    missing = [k for k in required if k not in p]
    if missing: raise ValueError('Missing required field(s): ' + ', '.join(missing))
    return p
def _dump(v): return json.dumps(v, ensure_ascii=False)
def _text(v, field, limit, empty=False):
    if not isinstance(v, str): raise ValueError(f'{field} must be a string')
    v = v.strip()
    if not v and not empty: raise ValueError(f'{field} cannot be empty')
    if len(v) > limit: raise ValueError(f'{field} must be at most {limit} characters')
    return v
def _get(d, kind, ident):
    if not isinstance(ident, str) or ident not in d[kind]: raise ValueError(f'{kind[:-1].capitalize()} not found: {ident}')
    return d[kind][ident]
def _id(): return str(uuid.uuid4())

class UserService(UserBase):
    def create_user(self, request):
        p=_parse(request,('name','display_name')); name=_text(p['name'],'name',64); display=_text(p['display_name'],'display_name',64); d=read_data()
        if any(x['name'].casefold()==name.casefold() for x in d['users'].values()): raise ValueError('User name must be unique')
        i=_id(); d['users'][i]={'id':i,'name':name,'display_name':display,'creation_time':_now()}; write_data(d); return _dump({'id':i})
    def list_users(self):
        d=read_data(); return _dump([{k:u[k] for k in ('name','display_name','creation_time')} for u in sorted(d['users'].values(),key=lambda x:x['creation_time'])])
    def describe_user(self, request):
        p=_parse(request,('id',)); u=_get(read_data(),'users',p['id']); return _dump({k:u[k] for k in ('name','display_name','creation_time')})
    def update_user(self, request):
        p=_parse(request,('id','user'))
        if not isinstance(p['user'],dict): raise ValueError('user must be an object')
        d=read_data(); u=_get(d,'users',p['id']); c=p['user']
        if 'name' in c and c['name'] != u['name']: raise ValueError('User name cannot be updated')
        if 'display_name' in c: u['display_name']=_text(c['display_name'],'display_name',128)
        write_data(d); return _dump({})
    def get_user_teams(self, request):
        p=_parse(request,('id',)); d=read_data(); _get(d,'users',p['id'])
        return _dump([{k:t[k] for k in ('name','description','creation_time')} for t in d['teams'].values() if p['id'] in t['members']])

class TeamService(TeamBase):
    def create_team(self, request):
        p=_parse(request,('name','description','admin')); name=_text(p['name'],'name',64); desc=_text(p['description'],'description',128,True); d=read_data(); _get(d,'users',p['admin'])
        if any(t['name'].casefold()==name.casefold() for t in d['teams'].values()): raise ValueError('Team name must be unique')
        i=_id(); d['teams'][i]={'id':i,'name':name,'description':desc,'admin':p['admin'],'members':[p['admin']],'creation_time':_now()}; write_data(d); return _dump({'id':i})
    def list_teams(self):
        d=read_data(); return _dump([{k:t[k] for k in ('name','description','creation_time','admin')} for t in sorted(d['teams'].values(),key=lambda x:x['creation_time'])])
    def describe_team(self, request):
        p=_parse(request,('id',)); t=_get(read_data(),'teams',p['id']); return _dump({k:t[k] for k in ('name','description','creation_time','admin')})
    def update_team(self, request):
        p=_parse(request,('id','team'))
        if not isinstance(p['team'],dict): raise ValueError('team must be an object')
        d=read_data(); t=_get(d,'teams',p['id']); c=p['team']
        if 'name' in c:
            n=_text(c['name'],'name',64)
            if any(x['id']!=t['id'] and x['name'].casefold()==n.casefold() for x in d['teams'].values()): raise ValueError('Team name must be unique')
            t['name']=n
        if 'description' in c: t['description']=_text(c['description'],'description',128,True)
        if 'admin' in c:
            _get(d,'users',c['admin']); t['admin']=c['admin']
            if c['admin'] not in t['members']: t['members'].append(c['admin'])
        write_data(d); return _dump({})
    def add_users_to_team(self, request): return self._members(request,True)
    def remove_users_from_team(self, request): return self._members(request,False)
    def _members(self, request, add):
        p=_parse(request,('id','users'))
        if not isinstance(p['users'],list) or len(p['users'])>50: raise ValueError('users must be a list of at most 50 user IDs')
        if len(set(p['users']))!=len(p['users']): raise ValueError('Duplicate user IDs are not allowed')
        d=read_data(); t=_get(d,'teams',p['id'])
        for i in p['users']: _get(d,'users',i)
        if add:
            m=list(dict.fromkeys(t['members']+p['users']))
            if len(m)>50: raise ValueError('A team cannot have more than 50 users')
            t['members']=m
        else:
            if t['admin'] in p['users']: raise ValueError('The team admin cannot be removed')
            t['members']=[i for i in t['members'] if i not in p['users']]
        write_data(d); return _dump({})
    def list_team_users(self, request):
        p=_parse(request,('id',)); d=read_data(); t=_get(d,'teams',p['id'])
        return _dump([{k:d['users'][i][k] for k in ('id','name','display_name')} for i in t['members']])

class ProjectBoardService(ProjectBoardBase):
    def create_board(self, request):
        p=_parse(request,('name','description','team_id')); n=_text(p['name'],'name',64); desc=_text(p['description'],'description',128,True); d=read_data(); _get(d,'teams',p['team_id'])
        if any(b['team_id']==p['team_id'] and b['name'].casefold()==n.casefold() for b in d['boards'].values()): raise ValueError('Board name must be unique for a team')
        i=_id(); d['boards'][i]={'id':i,'name':n,'description':desc,'team_id':p['team_id'],'creation_time':_text(p.get('creation_time') or _now(),'creation_time',64),'status':'OPEN','end_time':None,'task_ids':[]}; write_data(d); return _dump({'id':i})
    def close_board(self, request):
        p=_parse(request,('id',)); d=read_data(); b=_get(d,'boards',p['id'])
        if b['status']=='CLOSED': raise ValueError('Board is already closed')
        if any(d['tasks'][i]['status']!='COMPLETE' for i in b['task_ids']): raise ValueError('Cannot close board until all tasks are COMPLETE')
        b['status']='CLOSED'; b['end_time']=_now(); write_data(d); return _dump({})
    def add_task(self, request):
        p=_parse(request,('title','description','user_id','board_id')); title=_text(p['title'],'title',64); desc=_text(p['description'],'description',128,True); d=read_data(); b=_get(d,'boards',p['board_id']); _get(d,'users',p['user_id'])
        if b['status']!='OPEN': raise ValueError('Can only add tasks to an OPEN board')
        if p['user_id'] not in d['teams'][b['team_id']]['members']: raise ValueError('Assignee must belong to the board team')
        if any(d['tasks'][i]['title'].casefold()==title.casefold() for i in b['task_ids']): raise ValueError('Task title must be unique for a board')
        i=_id(); d['tasks'][i]={'id':i,'board_id':b['id'],'title':title,'description':desc,'user_id':p['user_id'],'creation_time':_text(p.get('creation_time') or _now(),'creation_time',64),'status':'OPEN'}; b['task_ids'].append(i); write_data(d); return _dump({'id':i})
    def update_task_status(self, request):
        p=_parse(request,('id','status'))
        if p['status'] not in ('OPEN','IN_PROGRESS','COMPLETE'): raise ValueError('status must be OPEN, IN_PROGRESS, or COMPLETE')
        d=read_data(); task=_get(d,'tasks',p['id'])
        if d['boards'][task['board_id']]['status']!='OPEN': raise ValueError('Cannot update tasks on a CLOSED board')
        task['status']=p['status']; write_data(d); return _dump({})
    def list_boards(self, request):
        p=_parse(request,('id',)); d=read_data(); _get(d,'teams',p['id'])
        return _dump([{'id':b['id'],'name':b['name']} for b in d['boards'].values() if b['team_id']==p['id'] and b['status']=='OPEN'])
    def export_board(self, request):
        p=_parse(request,('id',)); d=read_data(); b=_get(d,'boards',p['id']); out=BASE_DIR/'out'; out.mkdir(parents=True,exist_ok=True)
        safe=''.join(c if c.isalnum() or c in '-_' else '_' for c in b['name']).strip('_')[:40] or 'board'; filename=f"{safe}_{b['id'][:8]}.txt"; tasks=[d['tasks'][i] for i in b['task_ids']]
        lines=['='*72,f"PROJECT BOARD: {b['name']}",'='*72,f"Description : {b['description']}",f"Status      : {b['status']}",f"Created     : {b['creation_time']}",f"Closed      : {b['end_time'] or 'Not closed'}",f"Tasks       : {len(tasks)}",'', 'TASK DETAILS','-'*72]
        if not tasks: lines.append('No tasks have been added to this board.')
        for n,t in enumerate(tasks,1):
            user=d['users'].get(t['user_id'],{}); lines += [f"{n}. {t['title']} [{t['status']}]",f"   Assignee    : {user.get('display_name',user.get('name','Unknown'))}",f"   Description : {t['description']}",f"   Created     : {t['creation_time']}",'']
        (out/filename).write_text('\n'.join(lines)+'\n',encoding='utf-8'); return _dump({'out_file':filename})
