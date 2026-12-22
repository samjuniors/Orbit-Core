"""Durable, version-checked app build gate ledger (no AI agent executor).

Host coding agents do work; this ledger records evidence and required next gates
across MCP restarts. A reported code/test result is not independently verified.
"""
from __future__ import annotations
import json
import os
import hashlib
from pathlib import Path
import orbit_decisions
try:
    import orbit_windows_fs
except ImportError:  # pragma: no cover - packaged import guard
    orbit_windows_fs = None
from datetime import datetime,timezone

STAGES=('RESEARCH','PLAN','IMPLEMENT','VERIFY','PREVIEW','BROWSER_QA','REVIEW','CHECKPOINT','DONE')
# Old build rows retain STAGES exactly. New approved product types persist an
# explicit frozen per-build flow so later interview edits cannot rewrite history.
FLOWS=orbit_decisions.FLOWS

def flow_for(row):
    if row is None:return STAGES
    try:
        saved=json.loads(row['evidence_json'])
        value=saved.get('__orbit_flow') if isinstance(saved,dict) else None
    except (KeyError,TypeError,ValueError):
        return STAGES
    # Legacy/invalid local records must never turn a malformed flow
    # into an uncaught exception or a fabricated native QA stage.
    if (isinstance(value,list) and tuple(value) in ALL_FLOWS
            and row['stage'] in value):
        return tuple(value)
    return STAGES

def flow_for_project(conn,root,a):
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='orbit_project_intake'").fetchone():
        return STAGES
    r=conn.execute("SELECT status,profile_json FROM orbit_project_intake WHERE project=? AND root=?",
                   (a['project'],str(root))).fetchone()
    if not r or r['status']!='APPROVED':return STAGES
    try:kind=json.loads(r['profile_json'])['type']
    except (KeyError,ValueError,TypeError):return STAGES
    category=('native' if kind in {'mobile-app','desktop-app'} else
              'library' if kind in {'cli','sdk-library','plugin-mcp','api-service','data-automation'} else
              'platform' if kind=='os-platform' else 'web')
    return FLOWS[category]


# M3.1: bounded source snapshot. Local bytes, not a Git HEAD or an agent assertion.
# Dependency caches, generated outputs and Orbit state must not affect the QA identity.
QA_SOURCE_SUFFIXES = {'.html','.htm','.css','.scss','.js','.jsx','.mjs','.cjs',
    '.ts','.tsx','.vue','.svelte','.json','.yaml','.yml','.toml','.xml',
    '.py','.go','.rs','.java','.kt','.kts','.swift','.dart','.php','.rb',
    '.sql','.c','.cc','.cpp','.h','.hpp','.svg','.png','.jpg','.jpeg',
    '.gif','.webp','.ico'}
QA_SOURCE_NAMES = {'Dockerfile','Makefile','Containerfile','Gemfile','Podfile',
    'gradlew','gradlew.bat','Cargo.lock','pubspec.lock'}
QA_SKIP_DIRS = {'.git','.orbit','.hg','.svn','node_modules','vendor','dist',
    'build','coverage','.next','.nuxt','.svelte-kit','.venv','venv','__pycache__',
    '.pytest_cache','.tox','.gradle','.idea','.vscode','.expo','.dart_tool',
    'target','.turbo','.cache'}
QA_MAX_FILES = 1600
QA_MAX_FILE_BYTES = 16 * 1024 * 1024
QA_MAX_TOTAL_BYTES = 96 * 1024 * 1024


def code_fingerprint(root):
    """Hash bounded, project-local source/assets; fail closed on unsafe/incomplete scans.

    This is a *code and test source* identity, not a full runtime/security proof.
    Very large or symlinked source trees require a reviewed narrower QA strategy.
    """
    root = Path(root)
    digest = hashlib.sha256()
    count = 0
    total = 0
    try:
        def fail_scan(exc):
            raise exc
        for folder, dirs, files in os.walk(root, topdown=True, followlinks=False, onerror=fail_scan):
            base = Path(folder)
            dirs[:] = sorted(d for d in dirs if d not in QA_SKIP_DIRS)
            if any((base / d).is_symlink() for d in dirs):
                return None
            for name in sorted(files):
                path = base / name
                if path.suffix.lower() not in QA_SOURCE_SUFFIXES and name not in QA_SOURCE_NAMES:
                    continue
                if path.is_symlink() or not path.is_file():
                    return None
                size = path.stat().st_size
                count += 1
                total += size
                if count > QA_MAX_FILES or size > QA_MAX_FILE_BYTES or total > QA_MAX_TOTAL_BYTES:
                    return None
                rel = path.relative_to(root).as_posix().encode('utf-8')
                digest.update(len(rel).to_bytes(4,'big'))
                digest.update(rel)
                digest.update(size.to_bytes(8,'big'))
                with path.open('rb') as inp:
                    while True:
                        chunk = inp.read(131072)
                        if not chunk:
                            break
                        digest.update(chunk)
        return digest.hexdigest() if count else None
    except (OSError, ValueError, OverflowError):
        return None


def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')

def setup(conn):
    conn.execute('''CREATE TABLE IF NOT EXISTS build_runs(
        project TEXT NOT NULL, root TEXT NOT NULL, build_id TEXT NOT NULL,
        stage TEXT NOT NULL, revision INTEGER NOT NULL, objective TEXT NOT NULL,
        evidence_json TEXT NOT NULL, updated_at TEXT NOT NULL,
        PRIMARY KEY(project,root,build_id))''')
    conn.commit()

def validate_key(s):
    import re
    if not isinstance(s,str) or not re.fullmatch(r'[a-z][a-z0-9-]{0,39}',s):
        raise ValueError('build_id must be a lowercase slug')
    return s

def get(conn,root,a):
    key=validate_key(a['build_id'])
    row=conn.execute('SELECT * FROM build_runs WHERE project=? AND root=? AND build_id=?',
                    (a['project'],str(root),key)).fetchone()
    return dict(row) if row else None

def valid_approved_plan(evidence):
    """Host-reported approval + bounded task breakdown, not authenticated user consent."""
    try:
        doc=json.loads(evidence)
    except (ValueError,TypeError):
        return False
    if not isinstance(doc,dict) or set(doc)!={'title','summary','tasks','approval_method','approval_reference'}:
        return False
    if any(not isinstance(doc.get(k),str) or not 8<=len(doc[k].strip())<=350
           for k in ('title','summary')):
        return False
    if doc.get('approval_method') not in ('user_approved_plan','user_delegated_build'):
        return False
    if not isinstance(doc.get('approval_reference'),str) or not 8<=len(doc['approval_reference'])<=240:
        return False
    tasks=doc.get('tasks')
    return isinstance(tasks,list) and 1<=len(tasks)<=12 and all(
        isinstance(t,str) and 5<=len(t)<=140 for t in tasks)


def task_progress(conn,project,root):
    """Summary of persisted task ledger; never imply a host agent executed anything."""
    counts={}
    # The build ledger can be used stand-alone by test harnesses and earlier
    # installs before the specialist task table has been initialized.
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='orbit_agent_tasks'").fetchone():
        return {'registered':0,'finished':0,'counts':{},'completion_percent':None}
    for row in conn.execute(
        'SELECT status,COUNT(*) AS n FROM orbit_agent_tasks WHERE project=? AND project_root=? GROUP BY status',
        (project,str(root))):
        counts[row['status']]=row['n']
    if not counts:
        return {'registered':0,'finished':0,'counts':{},'completion_percent':None}
    total=sum(counts.values())
    finished=counts.get('REVIEW_ACCEPTED',0)
    return {'registered':total,'finished':finished,'counts':counts,
            'completion_percent':round(finished*100/total)}


# Shown when no build is active. Multi-step work should start as a previewed
# task plan, not a new build; compact resume keeps only 175 characters.
NO_BUILD_NEXT=('Multi-step or multi-file work: call orbit_task_plan with confirm_write=false '
               'to preview a task plan, then wait for approval. Never replay finished work.')


def recovery_brief(conn, root, project):
    """Small, read-only recover/continue view derived from actual local records."""
    # Unfinished builds are queried on their own so a long history of DONE builds can
    # never push a stalled build out of a recency window (and report ALL_DONE).
    columns='build_id,stage,revision,objective,updated_at,evidence_json'
    active=[dict(x) for x in conn.execute(
        'SELECT '+columns+''' FROM build_runs WHERE project=? AND root=? AND stage<>'DONE'
           ORDER BY updated_at DESC,build_id LIMIT 12''',(project,str(root))).fetchall()]
    latest=[dict(x) for x in conn.execute(
        'SELECT '+columns+''' FROM build_runs WHERE project=? AND root=?
           ORDER BY updated_at DESC,build_id LIMIT 12''',(project,str(root))).fetchall()]
    all_builds=latest or active
    progress=task_progress(conn,project,root)
    tasks=[]
    if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='orbit_agent_tasks'").fetchone():
        tasks=[{'task_key':x['task_key'],'status':x['status'],
                'step':x['step'],'role':x['role'],'goal':x['goal'][:180]}
               for x in conn.execute(
                   '''SELECT task_key,status,step,role,goal FROM orbit_agent_tasks
                      WHERE project=? AND project_root=? AND status<>'REVIEW_ACCEPTED'
                      ORDER BY updated_at DESC LIMIT 6''',(project,str(root)))]
    if len(active)>1:
        return {'status':'NEEDS_BUILD_SELECTION',
                'builds':[{'build_id':x['build_id'],'stage':x['stage'],'revision':x['revision']}
                          for x in active[:8]],
                'next':'Select a build ID; do not guess which parallel build to resume.',
                'task_progress':progress,'pending_tasks':tasks,
                'evidence_source':'persisted_local_sqlite'}
    if not active:
        return {'status':'ALL_DONE' if all_builds else 'NO_BUILD',
                'last_completed_build':all_builds[0]['build_id'] if all_builds else None,
                'next':NO_BUILD_NEXT,
                'task_progress':progress,'pending_tasks':tasks,
                'evidence_source':'persisted_local_sqlite'}
    selected=active[0]
    next_by_stage={
        'RESEARCH':'Inspect only relevant code/docs, compare reuse candidates, record sources and risks; never re-run old research.',
        'PLAN':'Present a concise editable task plan and ask for actual approval or explicit build delegation.',
        'IMPLEMENT':'Resume authorized scoped tasks; inspect only changed files and run targeted checks.',
        'VERIFY':'Run real tests/security and business-rule edge cases; record actual commands and exit codes.',
        'PREVIEW':'Confirm permission and start a managed loopback preview; HTTP readiness is not QA.',
        'BROWSER_QA':'Run approved real browser interactions and capture failures/screenshots.',
        'REVIEW':'Independently inspect changes, test evidence, open findings and any user-only milestone tests.',
        'CHECKPOINT':'Save the next step, blockers and verified result in Orbit-managed .orbit/STATE.md.',
    }
    ev=json.loads(selected['evidence_json'])
    paused=ev.get('__orbit_control',{})
    if isinstance(paused,dict) and paused.get('paused') is True:
        return {'status':'RESUME','build_id':selected['build_id'],'stage':selected['stage'],
                'revision':selected['revision'],'paused':True,
                'next':'Resume this paused Orbit build with revision confirmation; verify Git/tests before continuing.',
                'task_progress':progress,'pending_tasks':tasks,
                'evidence_source':'persisted_local_sqlite'}
    blockers=[{'stage':stage,'outcome':v.get('outcome'),
               'evidence':str(v.get('evidence',''))[:200]}
              for stage,v in ev.items() if isinstance(v,dict) and
              v.get('outcome') in ('FAIL','BLOCKED')][:4]
    return {'status':'RESUME','build_id':selected['build_id'],'stage':selected['stage'],
            'revision':selected['revision'],'next':next_by_stage.get(selected['stage'],'Inspect current persisted stage before acting.'),
            'blockers':blockers,'task_progress':progress,'pending_tasks':tasks,
            'evidence_source':'persisted_local_sqlite',
            'note':'Never treat saved caller-reported evidence as an independently executed check.'}


def feedback(conn,root,a):
    """Persist user feedback separately from stage PASS/FAIL.

    Native IDE artifacts remain the editable source of truth. A host-reported
    feedback reference records only the request and its acknowledged resolution.
    """
    row=get(conn,root,a)
    if not row:raise ValueError('Build not found')
    if row['revision']!=a['expected_revision']:
        return {'status':'STALE_REVISION','revision':row['revision'],'stage':row['stage']}
    if row['stage']=='DONE':
        return {'status':'HOLD','reason':'Completed builds need a new approved change request, not a retroactive mutation'}
    action=a['action']
    if action not in {'request','resolve'}:raise ValueError('Invalid feedback action')
    evidence=json.loads(row['evidence_json'])
    items=evidence.get('__orbit_feedback',[])
    if not isinstance(items,list):raise ValueError('Invalid persisted feedback')
    if action=='request':
        note=a.get('note','')
        ref=a.get('user_reference','')
        if not isinstance(note,str) or not 5<=len(note.strip())<=600:
            raise ValueError('Feedback requires 5–600 characters of text')
        if not isinstance(ref,str) or not 8<=len(ref)<=200:
            raise ValueError('Real user artifact/comment reference required')
        if any(x.get('status')=='OPEN' and x.get('reference')==ref and
               x.get('source')==a.get('source','plan') for x in items):
            return {'status':'ALREADY_RECORDED','reason':'This user comment already has an open request; do not duplicate it.'}
        if sum(item.get('status')=='OPEN' for item in items)>=8:
            return {'status':'HOLD','reason':'Resolve existing feedback before adding more requests'}
        item={'id':'f'+str(evidence.get('__orbit_feedback_seq',0)+1),
              'status':'OPEN','stage':row['stage'],'source':a.get('source','plan'),
              'note':note.strip(),'reference':ref,'created_at':now()}
        updated=[x for x in items if x['status']=='OPEN']+[
            x for x in items if x['status']=='RESOLVED'][-8:]
        updated.append(item)
        result='FEEDBACK_RECORDED'
    else:
        fid=a.get('feedback_id','')
        matches=[x for x in items if x['id']==fid and x['status']=='OPEN']
        if len(matches)!=1:return {'status':'HOLD','reason':'Feedback id is missing or already resolved'}
        resolution=a.get('resolution_evidence','')
        if not isinstance(resolution,str) or not 8<=len(resolution.strip())<=600:
            raise ValueError('Resolution needs actual changed artifact/test evidence')
        updated=[{**x,'status':'RESOLVED','resolution':resolution.strip(),
                  'resolved_at':now()} if x['id']==fid else x for x in items]
        result='FEEDBACK_RESOLVED'
    if a.get('confirm_write') is not True:
        return {'status':'PREVIEW_ONLY','action':action,'build_id':row['build_id'],
                'note':'No feedback state was written'}
    evidence['__orbit_feedback']=updated
    if action=='request':evidence['__orbit_feedback_seq']=int(item['id'][1:])
    with conn:
        cur=conn.execute('''UPDATE build_runs SET revision=revision+1,
              evidence_json=?,updated_at=? WHERE project=? AND root=? AND build_id=? AND revision=?''',
              (json.dumps(evidence),now(),a['project'],str(root),row['build_id'],row['revision']))
    if cur.rowcount!=1:return {'status':'STALE_REVISION'}
    return {'status':result,'run':public(get(conn,root,a)),
            'open_feedback':sum(x['status']=='OPEN' for x in updated),
            'note':'Host must re-check the actual artifact/changes and obtain owner approval when required.'}



# Issue #7: a small host-neutral lifecycle router over the existing build ledger.
# This module never executes Git, agents, models, tests or arbitrary project code.
import re

SCOPED_FLOWS = {
    'adopt': ('PLAN','IMPLEMENT','VERIFY','REVIEW','CHECKPOINT','DONE'),
    'fix': ('IMPLEMENT','VERIFY','REVIEW','CHECKPOINT','DONE'),
    'feature': ('PLAN','IMPLEMENT','VERIFY','REVIEW','CHECKPOINT','DONE'),
    'redesign': ('PLAN','IMPLEMENT','VERIFY','REVIEW','CHECKPOINT','DONE'),
    'refactor': ('PLAN','IMPLEMENT','VERIFY','REVIEW','CHECKPOINT','DONE'),
}
ALL_FLOWS = tuple(FLOWS.values()) + tuple(SCOPED_FLOWS.values())
LIFECYCLE_STEPS = {
    'start': ['Inspect project and selected checkpoint', 'Resume an unfinished build, adopt existing source or use approved intake for a new project'],
    'adopt': ['Verify existing source and canonical documents', 'Create a baseline-backed continuation plan', 'Preserve source, user data and completed work'],
    'resume': ['Select build if ambiguous', 'Reconcile checkpoint against current Git, files and tests', 'Continue only the verified next step'],
    'pause': ['Finish or safely interrupt the host task', 'Save an approved scoped checkpoint', 'Pause this Orbit build ledger only'],
    'preview_stop': ['Identify an Orbit-owned same-session preview_id', 'Preview orbit_preview_stop and obtain explicit host consent', 'Call orbit_preview_stop(confirm_stop=true); never kill other processes'],
    'fix': ['Reproduce the symptom', 'Inspect affected code and choose minimal patch', 'Run focused and regression checks'],
    'feature': ['Inspect existing behavior and contracts', 'Draft scoped change and obtain plan approval', 'Implement and regression-test without changing the old DONE build'],
    'redesign': ['Review existing design, accessibility and API/data contracts', 'Compare reusable and custom components', 'Approve and verify scoped UI changes'],
    'refactor': ['Establish behavior baseline', 'Refactor within stable contracts', 'Run regression and compatibility checks'],
    'review': ['Inspect changed files, tests and security impact', 'Record findings with evidence, no implied PASS'],
    'status': ['Read selected build and checkpoint', 'Verify Git state and tests before relying on saved evidence'],
    'new': ['Clarify the goal using adaptive intake', 'Approve an editable plan before implementation'],
    'custom': ['Interpret the user wording with the host model', 'Inspect only relevant existing project facts', 'Ask only if material ambiguity remains'],
}

def normalize_action(value):
    """Route common words conservatively; custom wording is never discarded."""
    if not isinstance(value,str) or not 1 <= len(value.strip()) <= 240:
        raise ValueError('action must be 1–240 characters')
    term=' '.join(value.casefold().split())
    if re.match(r'^(?:stop|pause|close|terminate) (?:the |my )?(?:local )?(?:dev )?(?:preview|server)\b',term):
        return 'preview_stop'
    exact={'stop':'pause','pause':'pause','hold':'pause','continue':'resume',
           'resume':'resume','restart':'resume','start':'start','begin':'start',
           'status':'status','inspect':'status','review':'review','test':'review',
           'debug':'fix','fix':'fix','repair':'fix','redesign':'redesign',
           'refactor':'refactor','new':'new','new project':'new',
           'add feature':'feature','feature':'feature','adopt':'adopt','adopt project':'adopt','custom':'custom'}
    if term in exact:return exact[term]
    if re.match(r'^(?:adopt|take over|onboard)\b',term):return 'adopt'
    # Explicit new-product requests still require baseline inspection by the host.
    if re.match(r'^(?:create|build|make) (?:me |us )?(?:a |an |new )?(?:mobile app|web app|android app|ios app|desktop app|website|application|app|project|product|api|cli|library)\b',term):
        return 'new'
    prefixes=((r'^(?:debug|fix|repair|diagnose)\b','fix'),
              (r'^(?:add|implement|build) (?:a |an |new )?features?\b','feature'),
              (r'^redesign\b','redesign'),(r'^refactor\b','refactor'),
              (r'^(?:review|test|audit)\b','review'),
              (r'^(?:continue|resume)\b','resume'),
              (r'^pause\b','pause'),(r'^stop\b','pause'),
              (r'^(?:start|open) (?:this |the )?project\b','start'),
              (r'^(?:status|inspect|where are we)\b','status'))
    return next((kind for pattern,kind in prefixes if re.search(pattern,term)), 'custom')

def project_signals(root):
    """Bounded name-only local inventory, never reads/runs an owner's source."""
    signals=[]
    known={'package.json','pyproject.toml','setup.py','Cargo.toml','go.mod',
           'pom.xml','build.gradle','build.gradle.kts','pubspec.yaml','CMakeLists.txt',
           'requirements.txt','Makefile','index.html','main.py','README.md','AGENTS.md'}
    roots={'src','app','apps','source','lib','server','client','api','packages',
           'tests','test','android','ios','.git'}
    for child in root.iterdir():
        if child.is_symlink():continue
        if child.name in known and child.is_file():
            signals.append(child.name)
        elif child.name in roots and child.is_dir():
            # An empty source folder is scaffolding, not evidence of written code.
            # Do not traverse source or inspect contents; only check for one child.
            if child.name=='.git' or next(child.iterdir(), None) is not None:
                signals.append(child.name+'/')
        if len(signals)>=12:break
    return sorted(signals)

def lifecycle_view(conn, root, a):
    """Read-only intent suggestion. The host owns reasoning, execution and approval."""
    action=normalize_action(a.get('action','status'))
    recovery=recovery_brief(conn,root,a['project'])
    signals=project_signals(root)
    # Owner documentation and empty Git folders do not establish existing code.
    non_code={'README.md','AGENTS.md','.git/'}
    code_signals=[x for x in signals if x not in non_code]
    docs_signals=[x for x in signals if x in non_code]
    saved=recovery['status']
    inferred=('in_progress' if saved in ('RESUME','NEEDS_BUILD_SELECTION') else
              'completed_recorded' if saved=='ALL_DONE' else
              'existing' if code_signals else 'new')
    declared=a.get('maturity')
    user_reported=declared in ('new','partially_built','existing','completed','maintained','stalled')
    maturity=declared+'_user_reported' if user_reported else inferred
    selected=None
    if a.get('build_id'):
        selected=get(conn,root,a)
        if selected is None:return {'status':'BUILD_NOT_FOUND','action':action,'build_id':a['build_id']}
    elif saved=='RESUME':
        selected=get(conn,root,{'project':a['project'],'build_id':recovery['build_id']})
    if saved=='NEEDS_BUILD_SELECTION' and not selected and action in ('resume','pause','start'):
        return {'status':'NEEDS_BUILD_SELECTION','action':action,
                'builds':recovery['builds'],'next_action':'Select build_id; never guess between unfinished builds.'}
    if selected and selected['stage']=='DONE' and action in ('pause','resume'):
        return {'status':'ALREADY_DONE','action':action,'build_id':selected['build_id'],
                'next_action':'Create a separately identified change request if further work is needed.'}
    pause=(json.loads(selected['evidence_json']).get('__orbit_control',{})
           if selected else {})
    if not isinstance(pause,dict):pause={}
    halted=pause.get('paused') is True
    missing_baseline=user_reported and declared in (
        'partially_built','existing','completed','maintained','stalled') and not (
        code_signals or saved!='NO_BUILD')
    next_action={
      'start':('Resume the existing build after checking current Git/tests.'
               if selected and selected['stage']!='DONE' else
               'Locate and inspect the reported project code before changing or creating files.'
               if missing_baseline else
               'Inspect existing code, then use change_kind=adopt with baseline_reference to continue.'
               if code_signals else 'Use approved adaptive intake for the new goal.'),
      'resume':('Confirm revision to resume the paused ledger.' if halted else
                'Reconcile recorded stage with Git status, modified paths and tests.'
                if selected else
                'No saved build; inspect existing code, Git and checkpoint before continuing.'
                if code_signals else
                'Locate project code/checkpoint first; no safe saved build to resume.'),
      'pause':'Save a revision-guarded pause; separately checkpoint via orbit_project_checkpoint.',
      'preview_stop':'Use orbit_preview_stop only with a known same-session preview_id and explicit approval.',
      'feature':'Anchor a new change build to a DONE build or an existing verified baseline.',
       'adopt':'Verify source, then use a change_kind=adopt build anchored to baseline_reference.',
      'fix':'Reproduce, patch and test without mandatory new-project intake.',
      'redesign':'Inspect current UX and preserve existing API/data contracts.',
      'refactor':'Verify behavioral baseline and preserve public contracts.',
      'review':'Review actual source/test evidence; do not invent a PASS.',
      'status':'Compare this read-only state with current Git and test evidence.',
      'new':('Inspect existing code before proposing a new project; do not overwrite it.'
             if code_signals else 'Use approved project intake; preserve any owner documents.'),
      'custom':'Use the host model to interpret this exact user intent proportionately.'
    }[action]
    return {'status':'PAUSED' if halted else 'READY','project':a['project'],
            'action':action,'raw_intent':a.get('action','status'),
            'maturity':maturity,'maturity_is_inferred':not user_reported,
            'maturity_evidence':'persisted_build_stage' if saved!='NO_BUILD' else
                                'code_or_manifest_names' if code_signals else 'no_code_markers',
            'observed_signals':signals,'observed_code_signals':code_signals,
            'observed_docs_signals':docs_signals,'recovery':recovery,
            'selected_build':({'build_id':selected['build_id'],'stage':selected['stage'],
                               'revision':selected['revision'],'paused':halted} if selected else None),
            'workflow':LIFECYCLE_STEPS[action],
            'next_action':next_action,'needs_decision':(
                'Choose an unfinished build' if saved=='NEEDS_BUILD_SELECTION' else
                'Locate the reported source folder' if missing_baseline else None),
            'doing':('Paused — resume requires confirmation' if halted else
                     selected['stage'] if selected else 'No saved active build'),
            'requires_git_test_verification':True,
            'host_action_executed':False,'user_data_modified':False,
            'preview_stop_requires_separate_tool':action=='preview_stop'}

def lifecycle_action(conn, root, a):
    """Only pause/unpause mutate, with explicit owner-host confirmation and CAS."""
    view=lifecycle_view(conn,root,a)
    action=view['action']
    if action not in ('pause','resume') or view['status'] in ('ALREADY_DONE','BUILD_NOT_FOUND','NEEDS_BUILD_SELECTION'):
        return view
    selected=view.get('selected_build')
    if not selected:return {**view,'status':'NO_UNFINISHED_BUILD'}
    paused=selected['paused']
    requested=action=='pause'
    if paused==requested:return {**view,'status':'ALREADY_PAUSED' if paused else 'NOT_PAUSED'}
    if a.get('expected_revision')!=selected['revision']:
        return {**view,'status':'STALE_REVISION'}
    reason=a.get('reason','')
    if reason and (not isinstance(reason,str) or len(reason)>400):
        raise ValueError('reason must be at most 400 characters')
    if a.get('confirm_write') is not True:
        return {**view,'status':'PREVIEW_ONLY',
                'proposed_pause':requested,'requires_confirmation':True}
    run=get(conn,root,{'project':a['project'],'build_id':selected['build_id']})
    evidence=json.loads(run['evidence_json'])
    evidence['__orbit_control']={'paused':requested,'updated_at':now(),
                                 'reason':reason[:400],'verified':False}
    with conn:
        cur=conn.execute('''UPDATE build_runs SET evidence_json=?,revision=revision+1,updated_at=?
           WHERE project=? AND root=? AND build_id=? AND revision=?''',
           (json.dumps(evidence),now(),a['project'],str(root),run['build_id'],run['revision']))
    if cur.rowcount!=1:return {**view,'status':'STALE_REVISION'}
    return {**view,'status':'PAUSED' if requested else 'RESUMED',
            'revision':run['revision']+1,'user_data_modified':True,
            'note':'Only the Orbit build ledger changed; host agents, previews and deployed processes were not stopped or started.'}

def experience_view(intake, recovery, run=None):
    """Host-renderable, read-only summary of *existing* persisted facts.

    This does not make LLM calls, approve decisions, advance a stage or claim an
    IDE panel is installed. All host actions still need permission and evidence.
    """
    state=intake.get('status','NOT_STARTED')
    result={'version':1,'mode':'guided','phase':'DISCOVERY',
            'headline':'Tell Orbit what you want to build',
            'summary':'Choose how much guidance you want; Orbit will not choose consequential requirements silently.',
            'next_action':{'label':'Choose scope-first or approved defaults','tool':'orbit_intake_propose'},
            'decision':None,'plan':None,'progress':None,'task_cards':[],
            'feedback':[],'open_feedback':0,
            'attention':[],'approval_required':False,
            'evidence_note':'Display data is derived from persisted host-reported state; no model or user approval is inferred.'}
    if intake.get('autonomy') in {'guided','assisted','trusted'}:
        result['mode']=intake['autonomy']
    if state=='PROPOSED':
        questions=intake.get('questions',[])
        answers=intake.get('answers',{})
        pending=next((q for q in questions if q.get('id') not in answers),None)
        result['phase']='DISCOVERY'
        result['headline']='A decision is needed' if pending else 'Review your project decisions'
        result['summary']='Answers are remembered; ask a follow-up only if the previous answer makes it necessary.'
        result['approval_required']=True
        if pending:
            result['decision']={'id':pending['id'],'prompt':pending['prompt'],
                'options':pending['options'][:5], 'recommended':pending['recommended'],
                'custom_allowed':True,'based_on':pending.get('based_on'),
                'reason':pending.get('rationale')}
            result['next_action']={'label':'Answer or type your own choice','tool':'orbit_intake_answer'}
        else:
            result['next_action']={'label':'Confirm the agreed brief','tool':'orbit_intake_approve'}
    elif state=='APPROVED':
        profile=intake.get('profile',{})
        result['summary']=str(profile.get('goal','Approved product decisions'))[:240]
        result['headline']='Decisions recorded'
        result['phase']='READY'
        result['next_action']={'label':'Research or resume the agreed build','tool':'orbit_build_begin'}

    status=recovery.get('status','NO_BUILD')
    result['task_cards']=[{'task_key':t['task_key'],'status':t['status'],
                           'goal':t.get('goal','')[:120]}
                          for t in recovery.get('pending_tasks',[])[:5]]
    # Explicit orbit_build_status(build_id=...) is already a build selection.
    # Never prompt to select again, nor show a different active build's stage.
    if run is not None:
        status='RESUME'
    if status=='NEEDS_BUILD_SELECTION':
        result.update(phase='CHOOSE_BUILD',headline='Which unfinished build should Orbit continue?',
                      approval_required=True,
                      next_action={'label':'Select a build before continuing','tool':'orbit_build_status'})
        result['decision']={'prompt':'Select an existing build','options':[
            x['build_id'] for x in recovery.get('builds',[])[:8]],
            'recommended':None,'custom_allowed':False}
        return result
    if status=='ALL_DONE':
        result.update(phase='COMPLETED',headline='No unfinished builds',
                      next_action={'label':'Review the result or request a new change','tool':'orbit_project_resume'})
        result['summary']='Latest completed build: '+str(recovery.get('last_completed_build',''))
        return result
    if status!='RESUME':
        return result
    if not run:
        result.update(phase='RESUME',headline='Resume saved work',
                      next_action={'label':str(recovery.get('next','Resume current build'))[:160],
                                   'tool':'orbit_build_status'})
        return result
    stages=flow_for({'evidence_json':json.dumps(run.get('evidence',{})),
                     'stage':run['stage']})
    stage=run['stage']
    paused=run.get('evidence',{}).get('__orbit_control',{})
    if isinstance(paused,dict) and paused.get('paused') is True:
        result.update(phase='PAUSED',headline='Build paused in Orbit',
                      summary='Host work and preview processes are not controlled by this ledger.',
                      next_action={'label':'Resume with the current build revision and inspect Git/tests',
                                   'tool':'orbit_project_action'})
        return result
    count=stages.index(stage) if stage in stages else 0
    result['progress']={'build_id':run['build_id'],'stage':stage,
                       'completed_stages':count,'total_stages':len(stages)-1,
                       'revision':run['revision'],'kind':'recorded-stage-not-quality-percentage'}
    result['phase']='PLAN_REVIEW' if stage=='PLAN' else ('BUILDING' if stage in {'IMPLEMENT','RESEARCH'}
                        else 'CHECKING' if stage in {'VERIFY','PREVIEW','BROWSER_QA','NATIVE_QA','REVIEW','CHECKPOINT'}
                        else 'COMPLETED')
    result['headline']={'RESEARCH':'Researching the best approach',
       'PLAN':'Review the plan before building','IMPLEMENT':'Building the agreed product',
       'VERIFY':'Checking behavior and edge cases','PREVIEW':'Preparing local preview',
       'BROWSER_QA':'Testing real browser interactions',
       'NATIVE_QA':'Testing the native experience','REVIEW':'Reviewing the work',
       'CHECKPOINT':'Saving progress','DONE':'Build completed'}.get(stage,'Continue Orbit build')
    selected_here=(recovery.get('build_id')==run['build_id'])
    next_text=recovery.get('next') if selected_here else None
    if not next_text:
        next_text={'RESEARCH':'Research existing components and risks for this build.',
                   'PLAN':'Show this build\'s editable plan and request approval.',
                   'IMPLEMENT':'Continue this build\'s approved implementation tasks.',
                   'VERIFY':'Run and review tests for this build.',
                   'PREVIEW':'Check the local preview for this build.',
                   'BROWSER_QA':'Run authorized browser checks for this build.',
                   'NATIVE_QA':'Run device/platform QA for this build.',
                   'REVIEW':'Review this build\'s changes and acceptance evidence.',
                   'CHECKPOINT':'Persist this build\'s verified checkpoint.',
                   'DONE':'Review the completed build or start a new change request.'}.get(stage,'Inspect current stage.')
    result['next_action']={'label':str(next_text)[:160],
                           'tool':'orbit_project_resume' if stage=='DONE' else
                                  'orbit_build_status' if stage=='PLAN' else 'orbit_build_advance'}
    if stage=='PLAN':
        result['approval_required']=True
        result['attention'].append('Present an editable plan and get real owner approval; approval cannot be inferred from this status.')
    record=run.get('evidence',{}).get('PLAN',{})
    if isinstance(record,dict) and record.get('outcome')=='PASS':
        try:
            plan=json.loads(record['evidence'])
            if valid_approved_plan(record['evidence']):
                result['plan']={'title':plan['title'],
                                'summary':plan['summary'],
                                'tasks':plan['tasks'][:12],
                                'approval_method':plan['approval_method'],
                                'approval_reported_by_host':True}
        except (TypeError,ValueError,KeyError):
            pass
    comments=run.get('evidence',{}).get('__orbit_feedback',[])
    if isinstance(comments,list):
        pending=[x for x in comments if isinstance(x,dict) and x.get('status')=='OPEN']
        result['open_feedback']=len(pending)
        result['feedback']=[{'id':x['id'],'source':x.get('source'),
             'note':x.get('note','')[:240],'stage':x.get('stage')}
            for x in pending[-4:]]
        if pending:
            result['attention'].insert(0,str(len(pending))+' user change request(s) need action.')
            result['next_action']={'label':'Revise the existing host artifact or Markdown plan and address requested changes',
                                   'tool':'orbit_build_feedback'}
            result['phase']='CHANGES_REQUESTED'
    result['attention'] += [
        'Recorded '+str(x.get('stage',''))+': '+str(x.get('outcome',''))+
        '. Review actual evidence before retrying.'
        for x in recovery.get('blockers',[])[:3]]
    result['attention']=result['attention'][:4]
    return result


def public(row):
    return {**{k:v for k,v in row.items() if k!='evidence_json'},'evidence':json.loads(row['evidence_json'])}

def begin(conn,root,a):
    key=validate_key(a['build_id'])
    objective=a['objective']
    if not isinstance(objective,str) or not 1<=len(objective)<=1500:
        raise ValueError('objective must be bounded text')
    row=get(conn,root,a)
    if row:return {'status':'EXISTS','run':public(row)}
    kind=a.get('change_kind')
    source_id=a.get('change_from')
    baseline=a.get('baseline_reference')
    if kind is not None and kind not in SCOPED_FLOWS:
        raise ValueError('change_kind must be a supported scoped change')
    if (source_id or baseline) and not kind:
        raise ValueError('Scoped changes require change_kind')
    if kind and bool(source_id)==bool(baseline):
        raise ValueError('Supply exactly one of change_from or baseline_reference')
    anchor=None
    if source_id:
        anchor=get(conn,root,{'project':a['project'],'build_id':source_id})
        if not anchor or anchor['stage']!='DONE':
            return {'status':'HOLD','reason':'change_from must reference a completed, immutable build in this project'}
    if baseline:
        if not isinstance(baseline,str) or not 8<=len(baseline.strip())<=240:
            raise ValueError('baseline_reference must identify a host-inspected baseline')
        markers=project_signals(root)
        code={'package.json','pyproject.toml','setup.py','Cargo.toml','go.mod',
              'pom.xml','build.gradle','pubspec.yaml','CMakeLists.txt',
              'src/','app/','apps/','source/','lib/','android/','ios/',
               'index.html','main.py','server/','client/','api/','packages/'}
        if not set(markers).intersection(code):
            return {'status':'HOLD','reason':'No bounded code/manifest signals; inspect the repo and use approved intake if new'}
    flow=SCOPED_FLOWS[kind] if kind else flow_for_project(conn,root,a)
    stage=flow[0]
    evidence={'__orbit_policy':'approval-v1','__orbit_flow':list(flow)}
    if not kind:
        # Newly created full builds require competitor and OSS comparison evidence.
        # Legacy builds remain untouched and keep their original RESEARCH schema.
        evidence['__orbit_research_policy']='comparison-v1'
    if kind:
        evidence['__orbit_change_kind']=kind
        evidence['__orbit_anchor']={'build_id':source_id,'revision':anchor['revision']} if anchor else {
            'host_reported_baseline':baseline.strip()}
    if a.get('confirm_write') is not True:
        return {'status':'PREVIEW_ONLY','project':a['project'],'root':str(root),'build_id':key,
                'stage':stage,'stages':list(flow),'anchor':evidence.get('__orbit_anchor'),
                'next':'Inspect scoped impact and obtain plan approval where required.' if kind else
                       'Research domain rules and reusable components before making the plan.'}
    with conn:
        conn.execute('INSERT INTO build_runs VALUES (?,?,?,?,?,?,?,?)',
                     (a['project'],str(root),key,stage,1,objective,json.dumps(evidence),now()))
    return {'status':'CREATED','run':public(get(conn,root,a))}

def current(conn,root,a):
    row=get(conn,root,a)
    return {'status':'FOUND','run':public(row),'stages':list(flow_for(row)),
            'task_progress':task_progress(conn,a['project'],root),
            'evidence_policy':'host-reported-except-recorded-browser-qa'} if row else {'status':'NOT_FOUND'}


def valid_stage_evidence(stage, evidence):
    if stage=='NATIVE_QA':
        try: report=json.loads(evidence)
        except (ValueError,TypeError):return False
        if not isinstance(report,dict) or set(report)!={'platforms','commands','interactions','accessibility'}:
            return False
        platforms=report['platforms']
        if not isinstance(platforms,list) or not 1<=len(platforms)<=3 or any(
            not isinstance(x,str) or
            x not in {'android','ios','macos','windows','linux'}
            for x in platforms):return False
        commands=report['commands']
        if not isinstance(commands,list) or not 1<=len(commands)<=8 or any(
            not isinstance(c,dict) or set(c)!={'command','exit_code'}
            or not isinstance(c['command'],str) or len(c['command'])<3
            or type(c['exit_code']) is not int or c['exit_code']!=0 for c in commands):return False
        return all(isinstance(report[k],list) and 1<=len(report[k])<=8 and
                   all(isinstance(item,str) and 5<=len(item)<=240 for item in report[k])
                   for k in ('interactions','accessibility'))
    if stage not in ('RESEARCH','VERIFY'):
        return True
    try:
        data=json.loads(evidence)
    except (ValueError,TypeError):
        return False
    if not isinstance(data,dict):
        return False
    if stage=='RESEARCH':
        if set(data)!={'task','candidates','decision','sources','risks'}:
            return False
        if any(not isinstance(data[x],str) or len(data[x].strip())<8 for x in ('task','decision')):
            return False
        keys=('candidates','sources','risks')
    else:
        if set(data)!={'commands','edge_cases','security'}:
            return False
        cmds=data['commands']
        if not isinstance(cmds,list) or not 1<=len(cmds)<=8:
            return False
        for c in cmds:
            if (not isinstance(c,dict) or set(c)!={'command','exit_code'} or
                not isinstance(c['command'],str) or len(c['command'])<3 or
                type(c['exit_code']) is not int or c['exit_code']!=0):
                return False
        keys=('edge_cases','security')
    return all(isinstance(data[x],list) and 1<=len(data[x])<=8 and
               all(isinstance(v,str) and 3<=len(v)<=240 for v in data[x])
               for x in keys)


# New full-build research gate. This checks structure and traceable pointers only;
# the coding host must actually visit sources, check licenses and assess freshness.
# Existing persisted builds without the marker continue to accept the v0.31 schema.
RESEARCH_ROUTES={'REUSE','ADAPT','INTEGRATE','BUILD_NEW','NO_BUILD'}
RESEARCH_V2_KEYS={'task','candidates','decision','sources','risks',
                  'competitors','open_source','exceptions','routes_considered',
                  'selected_route','unknowns','checked_on'}

def valid_research_comparison(evidence):
    try:
        report=json.loads(evidence)
    except (ValueError,TypeError):
        return False
    if not isinstance(report,dict) or set(report)!=RESEARCH_V2_KEYS:
        return False
    baseline={k:report[k] for k in ('task','candidates','decision','sources','risks')}
    if not valid_stage_evidence('RESEARCH',json.dumps(baseline)):
        return False
    checked=report['checked_on']
    if not isinstance(checked,str):
        return False
    try:
        if datetime.strptime(checked,'%Y-%m-%d').strftime('%Y-%m-%d')!=checked:
            return False
    except ValueError:
        return False
    routes=report['routes_considered']
    if (not isinstance(routes,list) or not 2<=len(routes)<=5 or
            len(set(str(x) for x in routes))!=len(routes) or
            any(not isinstance(x,str) or x not in RESEARCH_ROUTES for x in routes) or
            'BUILD_NEW' not in routes or
            not any(x in routes for x in ('REUSE','ADAPT','INTEGRATE','NO_BUILD')) or
            report['selected_route'] not in routes):
        return False
    if (not isinstance(report['unknowns'],list) or len(report['unknowns'])>6 or
            any(not isinstance(x,str) or not 4<=len(x.strip())<=240
                for x in report['unknowns'])):
        return False
    exceptions=report['exceptions']
    if not isinstance(exceptions,dict) or any(k not in {'competitors','open_source'} for k in exceptions):
        return False
    for section,fields in (('competitors',{'name','source','finding'}),
                           ('open_source',{'name','source','finding','license'})):
        options=report[section]
        if not isinstance(options,list) or len(options)>6:
            return False
        if not options:
            reason=exceptions.get(section)
            if not isinstance(reason,str) or not 16<=len(reason.strip())<=240:
                return False
        for item in options:
            if (not isinstance(item,dict) or set(item)!=fields or
                    any(not isinstance(item[k],str) or not 3<=len(item[k].strip())<=250
                        for k in fields) or
                    not item['source'].startswith('https://') or
                    not re.fullmatch(r'https://[^\s/@]+(?:/[^\s]*)?',item['source'])):
                return False
    return True


HOST_BROWSER_PROVIDERS = frozenset({
    'host_browser', 'host_browser_use', 'host_computer_use',
})
HOST_BROWSER_ACTIONS = frozenset({
    'click', 'fill', 'type', 'press', 'scroll', 'navigate', 'assert',
    'inspect', 'screenshot',
})


def validate_host_browser_qa(root, a):
    """Review a bounded native-host UI report against an actual Orbit preview.

    Host interaction records and approval references are CALLER-REPORTED;
    this does not execute a browser, authenticate consent or independently
    inspect screenshots. It allows host-native QA without requiring a second
    Python Playwright install, while preserving source/preview/revision guards.
    """
    report = a.get('host_browser_qa')
    mandatory = {
        'provider', 'tool_name', 'session_reference', 'screenshot_reference',
        'observed_url', 'approval_reference', 'permission_state', 'actions',
    }
    if not isinstance(report, dict) or set(report) != mandatory:
        raise ValueError('Host browser QA requires exact provider/tool/session/screenshot/url/approval/actions fields')
    if report['provider'] not in HOST_BROWSER_PROVIDERS:
        raise ValueError('Use a supported host-native browser or computer-use provider')
    if report['permission_state'] != 'APPROVED':
        raise ValueError('Host browser QA PASS requires caller-reported actual host approval; denied or unknown permission must HOLD')
    for key, minimum, maximum in (
            ('tool_name', 3, 100),
            ('session_reference', 8, 200),
            ('screenshot_reference', 8, 300),
            ('approval_reference', 8, 200)):
        value = report[key]
        if not isinstance(value, str) or not minimum <= len(value.strip()) <= maximum:
            raise ValueError('Host browser QA needs bounded, nonempty ' + key)
        if any(ord(ch) < 32 for ch in value):
            raise ValueError('Host browser QA references cannot contain control characters')
    actions = report['actions']
    if not isinstance(actions, list) or not 2 <= len(actions) <= 20:
        raise ValueError('Host browser QA requires 2..20 actual interaction/inspection reports')
    has_interaction = False
    has_verification = False
    for action in actions:
        if not isinstance(action, dict) or set(action) != {'kind', 'status', 'observation'}:
            raise ValueError('Invalid host browser action report')
        if action['kind'] not in HOST_BROWSER_ACTIONS or action['status'] != 'PASS':
            raise ValueError('Host browser QA cannot PASS with failed/unknown actions')
        observation = action['observation']
        if (not isinstance(observation, str) or not 8 <= len(observation.strip()) <= 400
                or any(ord(ch) < 32 for ch in observation)):
            raise ValueError('Each host browser action requires bounded observed evidence')
        has_interaction |= action['kind'] in {'click', 'fill', 'type', 'press', 'scroll'}
        has_verification |= action['kind'] in {'assert', 'inspect', 'screenshot'}
    if not has_interaction or not has_verification:
        raise ValueError('Host UI QA requires an actual interaction and a separate observation')
    import orbit_preview
    preview_id = a.get('preview_id')
    if not isinstance(preview_id, str):
        raise ValueError('Host browser QA requires an Orbit-managed preview_id')
    session = orbit_preview.SESSIONS.get(orbit_preview.preview_key(root, preview_id))
    if (not session or session['proc'].poll() is not None
            or orbit_preview.status(root, {'preview_id': preview_id}).get('status') != 'READY'):
        raise ValueError('Host browser QA requires a READY preview in this MCP session')
    expected_url = 'http://127.0.0.1:' + str(session['port']) + '/'
    if report['observed_url'] != expected_url:
        raise ValueError('Host UI test must target the exact Orbit preview origin and root URL')
    return {
        **report,
        'preview_id': preview_id,
        'preview_started_at': session['started_at'],
        'origin_policy_attested': False,
        'host_permission_attested': False,
        'screenshot_independently_verified': False,
        'host_execution_attested': False,
    }


def _read_checkpoint_text(root, *, windows_requested_root=None):
    """Read .orbit/STATE.md using handle pinning on Windows and symlink checks elsewhere."""
    if os.name == 'nt' and orbit_windows_fs is not None and orbit_windows_fs.WINDOWS_SAFE:
        return orbit_windows_fs.read_project_relative_text(
            root, ('.orbit', 'STATE.md'),
            windows_requested_root=windows_requested_root, max_bytes=24000,
        )
    checkpoint = Path(root) / '.orbit' / 'STATE.md'
    if checkpoint.parent.is_symlink() or checkpoint.is_symlink() or not checkpoint.is_file():
        return None
    return checkpoint.read_text(encoding='utf-8')


def advance(conn,root,a,*,windows_requested_root=None):
    row=get(conn,root,a)
    if not row: raise ValueError('Build not found')
    if row['revision']!=a['expected_revision']:
        return {'status':'STALE_REVISION','revision':row['revision'],'stage':row['stage']}
    if row['stage']=='DONE': return {'status':'ALREADY_DONE','run':public(row)}
    outcome=a['outcome']
    if outcome not in {'PASS','FAIL','BLOCKED'}: raise ValueError('outcome must be PASS/FAIL/BLOCKED')
    evidence=a['evidence']
    if not isinstance(evidence,str) or not 1<=len(evidence)<=4500:
        raise ValueError('evidence must be bounded text (max 4500 characters)')
    evidence_map=json.loads(row['evidence_json'])
    if evidence_map.get('__orbit_control',{}).get('paused') is True:
        return {'status':'HOLD','reason':'Build ledger is paused; resume with the current revision before advancing.'}
    flow=flow_for(row)
    if outcome=='PASS' and any(x.get('status')=='OPEN' for x in evidence_map.get('__orbit_feedback',[])
                               if isinstance(x,dict)):
        return {'status':'HOLD','reason':'Open user feedback must be addressed and recorded as resolved before advancing this stage'}
    if row['stage'] not in flow:return {'status':'HOLD','reason':'Persisted build flow is inconsistent; review stored state before continuing'}
    # Only newly created builds carry this marker; legacy PLAN-stage builds
    # must resume without a surprise migration or retroactive approval gate.
    if (row['stage']=='PLAN' and outcome=='PASS'
            and evidence_map.get('__orbit_policy')=='approval-v1'
            and not valid_approved_plan(evidence)):
        return {'status':'HOLD','reason':'Show/edit the plan, list bounded tasks and obtain actual user plan approval or explicit build delegation before implementation.'}
    if (row['stage']=='RESEARCH' and outcome=='PASS' and
            evidence_map.get('__orbit_research_policy')=='comparison-v1'):
        if not valid_research_comparison(evidence):
            return {'status':'HOLD','reason':('Fresh product RESEARCH requires an evidence-backed competitor/open-source comparison, '
                   'source links, dated findings, considered reuse/build routes and explicit unknowns before PLAN. '
                   'See source/skills/orbit/references/RESEARCH-FIRST.md. Sources are host-reported, not independently verified.')}
    elif outcome=='PASS' and not valid_stage_evidence(row['stage'],evidence):
        return {'status':'HOLD','reason':'RESEARCH/VERIFY PASS needs structured task, reuse, command, edge-case and security evidence.'}
    # A readiness probe is evidence of a live local app server, not a functional pass.
    if row['stage']=='PREVIEW' and outcome=='PASS':
        import orbit_preview
        preview_id=a.get('preview_id')
        if not preview_id or orbit_preview.status(root,{'preview_id':preview_id}).get('status')!='READY':
            return {'status':'HOLD','reason':'A managed local preview must actually be READY in this MCP session'}
    if row['stage']=='CHECKPOINT' and outcome=='PASS':
        text=_read_checkpoint_text(root,windows_requested_root=windows_requested_root)
        if text is None or '<!-- ORBIT_NATIVE_CHECKPOINT_START -->' not in text:
            return {'status':'HOLD','reason':'Write an Orbit-managed .orbit/STATE.md checkpoint with actual evidence first'}
        project_line=re.search(r'^Project: (.+)$',text,re.M)
        updated_line=re.search(r'^Updated UTC: (\S+)$',text,re.M)
        # Fields written by orbit_project_checkpoint are validated when present; a hand-written
        # bare marker (legacy) is still accepted as caller-reported evidence.
        if ((project_line and project_line.group(1).strip()!=a['project'])
                or (updated_line and updated_line.group(1)<row['updated_at'])):
            return {'status':'HOLD','reason':'.orbit/STATE.md must be an Orbit checkpoint for this project written after this build entered CHECKPOINT; save a fresh checkpoint first'}
    # Host-native actions are observed by the coding host, not performed by Orbit.
    # An explicit host report is a lower-assurance path, not a Playwright PASS.
    if a.get('host_browser_qa') is not None and (row['stage'] != 'BROWSER_QA' or outcome != 'PASS'):
        raise ValueError('host_browser_qa is only accepted for BROWSER_QA PASS')
    host_ui_qa = None
    if row['stage']=='BROWSER_QA' and outcome=='PASS' and a.get('host_browser_qa') is not None:
        host_ui_qa = validate_host_browser_qa(root, a)
    # Ordinary Playwright-based QA retains its existing independent source/preview gate.
    if row['stage']=='BROWSER_QA' and outcome=='PASS' and host_ui_qa is None:
        rec=conn.execute('SELECT status,summary FROM browser_results WHERE project=? AND root=? AND build_id=? ORDER BY id DESC LIMIT 1',
                         (a['project'],str(root),row['build_id'])).fetchone()
        try:
            recorded=json.loads(rec['summary']) if rec else {}
        except (ValueError,TypeError):
            recorded={}
        actions=recorded.get('actions')
        if (not rec or rec['status']!='PASS' or not isinstance(actions,list)
                or not actions or not all(isinstance(x,dict) and x.get('status')=='PASS' for x in actions)):
            return {'status':'HOLD','reason':'No recorded passing interactive Playwright browser QA result for this build'}
        # A test that attempted forbidden network access cannot certify PASS,
        # even if a forged/legacy record lists only passing UI actions.
        if recorded.get('blocked_remote_hosts'):
            return {'status':'HOLD','reason':'Browser QA attempted a forbidden network origin; inspect the blocked hosts and rerun approved QA'}
        # Legacy/unbound records cannot certify currently edited code or a new preview.
        if recorded.get('qa_build_revision')!=row['revision']:
            return {'status':'HOLD','reason':'Browser QA record belongs to a different build revision; rerun QA'}
        live_hash=code_fingerprint(root)
        if not live_hash or recorded.get('source_fingerprint')!=live_hash:
            return {'status':'HOLD','reason':'Browser QA is stale or has no source snapshot; rerun QA after source changes'}
        import orbit_preview
        preview_id=a.get('preview_id')
        if not preview_id or recorded.get('preview_id')!=preview_id:
            return {'status':'HOLD','reason':'Browser QA preview identity missing or mismatched; rerun QA'}
        session=orbit_preview.SESSIONS.get(orbit_preview.preview_key(root,preview_id))
        if (not session or session['proc'].poll() is not None
                or recorded.get('preview_started_at')!=session.get('started_at')):
            return {'status':'HOLD','reason':'Browser QA was run in a different preview generation or MCP session; rerun QA'}
        if orbit_preview.status(root,{'preview_id':preview_id}).get('status')!='READY':
            return {'status':'HOLD','reason':'Browser QA preview is not currently READY; rerun or restart QA'}
    # Native-device and host-CLI verification have no Orbit-owned test runner.
    # Pin the host-reported evidence to the current bounded SOURCE bytes and
    # exact build revision at approval time. A recorded command exit code
    # never independently proves its execution or the real target platform.
    # Existing web QA keeps its separate Playwright/browser-record gate.
    pin_host_qa = (outcome == 'PASS' and
                   (host_ui_qa is not None or row['stage'] == 'NATIVE_QA' or
                    (row['stage'] == 'VERIFY' and
                     'BROWSER_QA' not in flow and 'NATIVE_QA' not in flow)))
    source_pin = None
    if pin_host_qa:
        source_pin = code_fingerprint(root)
        if source_pin is None:
            return {'status':'HOLD','reason':(
                'Cannot bind host-reported QA to a complete bounded source '
                'snapshot; inspect unsafe or oversized source first.')}
    if a.get('confirm_write') is not True:
        return {'status':'PREVIEW_ONLY','stage':row['stage'], 'next_stage':flow[flow.index(row['stage'])+1] if outcome=='PASS' else row['stage'],
                'source_pin_required':pin_host_qa,'source_pin_available':source_pin is not None}
    evidence_map[row['stage']]={'outcome':outcome,'evidence':evidence,'updated_at':now(),
                                'verification':('host-native-browser-caller-reported' if host_ui_qa is not None else
                                                'browser-tool' if row['stage']=='BROWSER_QA' and outcome=='PASS' else
                                                'caller-reported-not-attested')}
    if pin_host_qa:
        evidence_map[row['stage']].update(
            source_fingerprint=source_pin,
            qa_build_revision=row['revision'],
            qa_project=a['project'],
            qa_build_id=row['build_id'],
            qa_stage=row['stage'],
            source_identity_kind='BOUNDED_LOCAL_FILES_FINGERPRINT',
            evidence_independently_verified=False,
            host_execution_attested=False,
        )
    if host_ui_qa is not None:
        evidence_map[row['stage']].update(
            host_browser_qa=host_ui_qa,
            preview_id=host_ui_qa['preview_id'],
            preview_started_at=host_ui_qa['preview_started_at'],
            host_execution_attested=False,
            screenshot_independently_verified=False,
            host_permission_verified=False,
        )
    new_stage=flow[flow.index(row['stage'])+1] if outcome=='PASS' else row['stage']
    with conn:
        cursor=conn.execute('''UPDATE build_runs SET stage=?,revision=revision+1,evidence_json=?,updated_at=?
             WHERE project=? AND root=? AND build_id=? AND revision=?''',
             (new_stage,json.dumps(evidence_map),now(),a['project'],str(root),row['build_id'],row['revision']))
    if cursor.rowcount!=1:return {'status':'STALE_REVISION'}
    return {'status':'ADVANCED' if outcome=='PASS' else 'RECORDED_'+outcome,'run':public(get(conn,root,a))}

def save_browser(conn,root,a,result):
    row=get(conn,root,a)
    if not row or row['stage']!='BROWSER_QA':
        raise ValueError('Browser result requires an active BROWSER_QA build')
    if result['status']=='PASS' and result.get('blocked_remote_hosts'):
        raise ValueError('Browser QA attempted a forbidden network origin; rerun approved QA')
    if result['status']=='PASS' and (
            not result.get('source_fingerprint')
            or result['source_fingerprint']!=code_fingerprint(root)
            or result.get('preview_id')!=a.get('preview_id',result.get('preview_id'))
            or not isinstance(result.get('preview_started_at'),(int,float))):
        raise ValueError('QA source/preview changed or snapshot unavailable; rerun browser QA')
    summary={k:v for k,v in result.items() if k in {
        'url','viewport','title','actions','errors','failures','screenshot',
        'blocked_remote_hosts','source_fingerprint','preview_id','preview_started_at',
        'engine','verified_by'}}
    summary['qa_build_revision']=row['revision']
    with conn:
        conn.execute('INSERT INTO browser_results (project,root,build_id,status,summary,created_at) VALUES (?,?,?,?,?,?)',
                     (a['project'],str(root),a['build_id'],result['status'],json.dumps(summary),now()))
    return result

def setup_browser(conn):
    conn.execute('''CREATE TABLE IF NOT EXISTS browser_results(id INTEGER PRIMARY KEY AUTOINCREMENT,
    project TEXT NOT NULL,root TEXT NOT NULL,build_id TEXT NOT NULL,status TEXT NOT NULL,
    summary TEXT NOT NULL, created_at TEXT NOT NULL)''')
    conn.commit()
