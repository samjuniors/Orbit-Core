"""Read-only product capability and model recommendation router.

All library/model catalogs are research recommendations, not installation, connection,
version, entitlement, benchmark or permission verification. Host owns model switches.
"""
from __future__ import annotations

import re
from datetime import datetime

TYPES={'website','web-app','desktop-app','mobile-app','api-service','cli','sdk-library','plugin-mcp','os-platform','game','data-automation','other'}
HOSTS={'antigravity','claude-code','codex','vscode','generic'}
PLATFORMS={'web','android','ios','macos','windows','linux','server','embedded'}
TASKS={'read','research','documentation','design','implementation','qa','review','security','architecture'}
ROLES={'orbit','orbit-architect','orbit-frontend','orbit-backend','orbit-data','orbit-security',
       'orbit-qa','orbit-devops','orbit-ux','orbit-writer','orbit-research','orbit-reviewer','orbit-integrator',
       'orbit-project-manager','orbit-creative-director','orbit-software-engineer'}
FLOWS={
    'web':('RESEARCH','PLAN','IMPLEMENT','VERIFY','PREVIEW','BROWSER_QA','REVIEW','CHECKPOINT','DONE'),
    'native':('RESEARCH','PLAN','IMPLEMENT','VERIFY','NATIVE_QA','REVIEW','CHECKPOINT','DONE'),
    'library':('RESEARCH','PLAN','IMPLEMENT','VERIFY','REVIEW','CHECKPOINT','DONE'),
    'platform':('RESEARCH','PLAN','IMPLEMENT','VERIFY','REVIEW','CHECKPOINT','DONE'),
}
# Small verified-source research index. Nothing is installed or executed from here.
CATALOG=(
    ('astryx','UI components','web','react,stylex','https://astryx.atmeta.com/components',
     'Meta MIT open-source design system, React 19+; StyleX authors internals but consumer styling can use CSS or Tailwind. CLI and custom integrations.'),
    ('shadcn-ui','UI components','web','react,tailwind','https://ui.shadcn.com/docs',
     'Copyable, ownable source components; review registry licenses/compatibility.'),
    ('radix-primitives','UI primitives','web','react','https://www.radix-ui.com/primitives/docs/overview/introduction',
     'Unstyled accessible primitives useful for custom visual design.'),
    ('react-aria','UI primitives','web','react','https://react-aria.adobe.com/',
     'Accessible React interaction primitives; inspect actual package compatibility.'),
    ('vercel-ui-sdk','UI primitives','web','react,vue,svelte,solid,web-components',
     'https://github.com/vercel-labs/ui',
     'Beta behavior primitives and framework adapters; not a visual design system. Explicit dependency approval and API compatibility checks required.'),
    ('lucide','icons','web','react,vue,svelte,vanilla,web-components',
     'https://lucide.dev/',
     'Icon family reference; reuse the current project icon set first and check consistent sizes and licensing.'),
    ('motion','animation','web','react',
     'https://motion.dev/',
     'Optional animation library for React; prefer existing CSS for simple motion and honor reduced-motion preferences.'),
    ('native-web','platform APIs','web','vanilla,html,typescript,javascript',
     'https://developer.mozilla.org/en-US/docs/Web/API',
     'Prefer semantic HTML and web platform APIs for appropriately simple web apps.'),
    ('expo','mobile framework','android,ios','react,react-native,typescript',
     'https://docs.expo.dev/get-started/create-a-project/',
     'Shared React Native Android/iOS; verify native capability requirements.'),
    ('flutter','mobile framework','android,ios','flutter,dart',
     'https://docs.flutter.dev/','Cross-platform Dart UI; review build tooling and target support.'),
    ('jetpack-compose','native mobile UI','android','kotlin,android',
     'https://developer.android.com/develop/ui/compose',
     'Google Android native declarative UI; use platform testing/tooling.'),
    ('swiftui','native mobile UI','ios,macos','swift,swiftui',
     'https://developer.apple.com/documentation/swiftui',
     'Apple native UI; iOS build/signing needs compatible Apple tooling.'),
    ('context7','documentation MCP','any','any','https://github.com/upstash/context7',
     'Version-aware library documentation via optional MCP; never a component library.'),
    ('impeccable','design skill','web','any','https://impeccable.style/',
     'UI critique/polish guidance, not a component framework.'),
    ('agent-browser','browser QA','web','any','https://github.com/vercel-labs/agent-browser',
     'Optional browser automation; not a UI kit or replacement for real QA evidence.'),
)
HOST_ROUTING={
    'antigravity':'Host-supported custom agent model setting or subagent tier in compatible Antigravity 2.0/CLI; check exact installed IDE and visible invocation API.',
    'claude-code':'Claude Code subagents support model aliases and per-call model override; current host must confirm model access.',
    'codex':'Codex subagents may use per-role model configs and spawn overrides; check configured agents and signed-in availability.',
    'vscode':'VS Code Local subagents can use a model parameter or custom-agent model preference, subject to harness and cost tier.',
    'generic':'No host model control verified; inherit the parent model.',
}

def _tier(name):
    t=name.lower()
    if any(x in t for x in ('haiku','flash','mini','nano','small')):return 'fast'
    if any(x in t for x in ('opus','argon','reasoning-high','xhigh','deep')):return 'deep'
    if any(x in t for x in ('sonnet','pro','codex','gpt','gemini','fable')):return 'balanced'
    return 'unknown'

def _capacity_timestamp(value, field):
    if not isinstance(value, str) or not 1 <= len(value) <= 64:
        raise ValueError(field + ' must be an ISO-8601 timestamp')
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError as exc:
        raise ValueError(field + ' must be an ISO-8601 timestamp') from exc
    if parsed.tzinfo is None:
        raise ValueError(field + ' must include a timezone')
    return value


def capacity_observation(report):
    """Normalize separate host-capacity signals; never infer provider/account quota.

    All observations are caller-reported and untrusted. This is an advisory
    interpretation only: no checkpoint, scheduling, throttling or host action.
    """
    if not isinstance(report, dict) or set(report) - {
            'context_window', 'rate_limit', 'host_availability', 'worker_pool'}:
        raise ValueError('capacity_report must contain only supported observations')
    result = {
        'context_window': {'status': 'UNKNOWN', 'checkpoint_recommended': False},
        'rate_limit': {'state': 'UNKNOWN', 'recommended_action': 'NO_SIGNAL'},
        'host_availability': {'state': 'UNKNOWN', 'recommended_action': 'NO_SIGNAL'},
        'worker_capacity': {'status': 'UNKNOWN', 'recommended_action': 'NO_SIGNAL'},
        'account_usage': {'status': 'UNKNOWN',
                          'reason': 'No authoritative account quota or reset telemetry was supplied.'},
        'telemetry_caller_reported': True,
        'telemetry_independently_verified': False,
        'actions_executed': False,
        'provider_fallback_attempted': False,
    }
    allowed = {
        'context_window': {'used_tokens', 'total_tokens', 'observed_at', 'source'},
        'rate_limit': {'state', 'observed_at', 'source'},
        'host_availability': {'state', 'observed_at', 'source'},
        'worker_pool': {'active_workers', 'worker_limit', 'observed_at', 'source'},
    }
    for name, fields in allowed.items():
        item = report.get(name)
        if item is None:
            continue
        if not isinstance(item, dict) or set(item) != fields:
            raise ValueError(name + ' observation has an invalid shape')
        _capacity_timestamp(item['observed_at'], name + '.observed_at')
        if not isinstance(item['source'], str) or not 1 <= len(item['source'].strip()) <= 100:
            raise ValueError(name + '.source must identify the reporting host/source')
    if 'context_window' in report:
        item = report['context_window']
        used, total = item['used_tokens'], item['total_tokens']
        if (type(used) is not int or type(total) is not int or
                used < 0 or total < 1 or used > total or total > 10**12):
            raise ValueError('Invalid context-window token counts')
        pct = round(100 * used / total, 1)
        state = 'CRITICAL' if pct >= 90 else 'PRESSURE' if pct >= 80 else 'NORMAL'
        result['context_window'] = {
            'status': state, 'used_tokens': used, 'total_tokens': total,
            'remaining_tokens': total - used, 'utilization_percent': pct,
            'observed_at': item['observed_at'], 'source': item['source'],
            'checkpoint_recommended': pct >= 80,
            'next_step': ('Prepare a host-native checkpoint before continuing if practical.'
                          if pct >= 80 else 'Continue under the host’s normal context policy.'),
        }
    if 'rate_limit' in report:
        item = report['rate_limit']
        state = item['state']
        if state not in {'CLEAR', 'WARNING', 'BLOCKED', 'UNKNOWN'}:
            raise ValueError('Unsupported rate-limit state')
        result['rate_limit'] = {
            'state': state, 'observed_at': item['observed_at'],
            'source': item['source'],
            'recommended_action': (
                'HOLD_HOST_WORK_AND_WAIT_FOR_HOST_GUIDANCE' if state == 'BLOCKED' else
                'REDUCE_NEW_WORK_AND_CHECK_HOST_STATUS' if state == 'WARNING' else
                'NO_SIGNAL' if state == 'UNKNOWN' else 'NO_CAPACITY_ACTION_INDICATED'),
        }
    if 'host_availability' in report:
        item = report['host_availability']
        state = item['state']
        if state not in {'AVAILABLE', 'BUSY', 'UNAVAILABLE', 'UNKNOWN'}:
            raise ValueError('Unsupported host-availability state')
        result['host_availability'] = {
            'state': state, 'observed_at': item['observed_at'],
            'source': item['source'],
            'recommended_action': (
                'HOLD_NEW_HOST_WORK' if state == 'UNAVAILABLE' else
                'DEFER_NONURGENT_WORK' if state == 'BUSY' else
                'NO_SIGNAL' if state == 'UNKNOWN' else 'HOST_REPORTED_AVAILABLE'),
        }
    if 'worker_pool' in report:
        item = report['worker_pool']
        active, limit = item['active_workers'], item['worker_limit']
        if (type(active) is not int or type(limit) is not int or
                active < 0 or limit < 1 or active > 64 or limit > 64 or active > limit):
            raise ValueError('Invalid worker-pool capacity')
        full = active >= limit
        result['worker_capacity'] = {
            'status': 'AT_CAPACITY' if full else 'CAPACITY_REPORTED',
            'active_workers': active, 'worker_limit': limit,
            'observed_at': item['observed_at'], 'source': item['source'],
            'recommended_action': 'DEFER_NEW_DELEGATION' if full else 'CAPACITY_REPORTED_NOT_AUTHORIZED',
        }
    return result


def model_route(role,task,complexity,models,host,budget,capacity_report=None):
    if host not in HOSTS or role not in ROLES or task not in TASKS or budget not in {'economy','balanced','quality'}:
        raise ValueError('Unsupported host, role, task or budget')
    if complexity not in {'simple','moderate','complex','high-assurance'}:
        raise ValueError('Unknown complexity')
    if not isinstance(models,list) or len(models)>20 or any(not isinstance(x,str) or not 1<=len(x.strip())<=100 for x in models):
        raise ValueError('available_models must be 0..20 bounded names reported by host')
    if task in {'architecture','security'} and complexity in {'complex','high-assurance'}:
        tier='deep'
    elif task in {'architecture','security','review','implementation'} and complexity!='simple':
        tier='balanced' if budget!='quality' else 'deep'
    elif task in {'read','research','documentation'}:
        tier='fast' if budget=='economy' else 'balanced'
    else:
        tier='fast' if budget=='economy' and complexity=='simple' else 'balanced'
    if complexity=='high-assurance' and tier=='fast':tier='balanced'
    order={'fast':('fast','balanced','deep','unknown'),
           'balanced':('balanced','deep','fast','unknown'),
           'deep':('deep','balanced','fast','unknown')}[tier]
    clean=list(dict.fromkeys(x.strip() for x in models))
    chosen=next((m for k in order for m in clean if _tier(m)==k),None)
    insufficient=bool(tier=='deep' and chosen and complexity=='high-assurance'
                      and _tier(chosen)!='deep')
    suggested=None if insufficient else chosen
    selection_status=('REQUIRES_MODEL_QUALITY_REVIEW' if insufficient else
                      'HOST_REPORTED_UNVERIFIED' if chosen else 'INHERIT_HOST_MODEL')
    result = {'role':role,'task':task,'host':host,'desired_tier':tier,
              'available_models_reported':len(clean),
              'recommended_model':suggested, 'selection_status':selection_status,
              'chosen_tier':_tier(suggested) if suggested else None,
              'tier_fallback':bool(suggested and _tier(suggested)!=tier),
              'host_control_guidance':HOST_ROUTING[host],
              'no_switch_executed':True,
              'cost_note':'Heuristic only. No real-time quotas, price, billing, entitlements or benchmark measurements.',
              'permission_note':'Do not spawn another CLI, switch providers/accounts, spend credits or edit host model settings without explicit host/user authorization.'}
    if capacity_report is not None:
        result['capacity'] = capacity_observation(capacity_report)
    return result

def components(product_type,platforms,stack,preference):
    if product_type not in TYPES or preference not in {'balanced','reuse','custom'}:
        raise ValueError('Unknown product type or component preference')
    if not isinstance(platforms,list) or len(platforms)>6 or any(p not in PLATFORMS for p in platforms):
        raise ValueError('Invalid platforms')
    if not isinstance(stack,str) or len(stack)>160:raise ValueError('Invalid stack')
    wants=set(platforms)
    if product_type in {'website','web-app'}:wants.add('web')
    if product_type=='mobile-app' and not wants:wants={'android','ios'}
    if product_type in {'sdk-library','cli','api-service','plugin-mcp','os-platform','data-automation'}:
        wants= wants or {'server'}
    lower=stack.lower()
    if product_type=='desktop-app' and re.search(r'\belectron\b|\btauri\b|\breact\b|\bwebview\b|\bvue\b|\bsvelte\b',lower):
        wants.add('web')  # Web-rendered desktop UI; do not force native SwiftUI/Compose.
    flags={
        'react':bool(re.search(r'\breact\b|\bnext(?:\.js)?\b',lower)),
        'stylex':'stylex' in lower,
        'tailwind':'tailwind' in lower,
        'vanilla':bool(re.search(r'\bvanilla\b|\bplain html\b',lower)),
        'flutter':'flutter' in lower or 'dart' in lower,
        'swift':'swift' in lower,
        'kotlin':'kotlin' in lower,
    }
    result=[]
    for ident,kind,platform,stacks,url,why in CATALOG:
        permitted=set(platform.split(','))
        if 'any' not in permitted and not wants.intersection(permitted):continue
        if product_type in {'sdk-library','cli','api-service','plugin-mcp','os-platform','data-automation'} and kind in {'UI components','UI primitives','mobile framework','native mobile UI','browser QA','icons','animation'}:continue
        if ident=='astryx':
            status='INCOMPATIBLE_STACK' if re.search(r'\breact\s*(?:1[0-8]|[1-9])\b',lower) else 'REVIEW_MATCH' if flags['react'] else 'REVIEW_COMPATIBILITY' if not lower else 'INCOMPATIBLE_STACK'
        elif ident in {'shadcn-ui','radix-primitives','react-aria'}:
            status='REVIEW_MATCH' if flags['react'] and (ident!='shadcn-ui' or flags['tailwind']) else 'REVIEW_COMPATIBILITY' if not lower else 'INCOMPATIBLE_STACK'
        elif ident=='vercel-ui-sdk':
            supported=flags['react'] or any(x in lower for x in ('vue','svelte','solid','web component'))
            status='REVIEW_MATCH' if supported else 'REVIEW_COMPATIBILITY' if not lower else 'INCOMPATIBLE_STACK'
        elif ident=='motion':
            status='REVIEW_MATCH' if flags['react'] else 'REVIEW_COMPATIBILITY' if not lower else 'INCOMPATIBLE_STACK'
        elif ident=='lucide':
            supported=flags['react'] or flags['vanilla'] or any(x in lower for x in ('vue','svelte','web component'))
            status='REVIEW_MATCH' if supported else 'REVIEW_COMPATIBILITY' if not lower else 'INCOMPATIBLE_STACK'
        elif ident=='native-web':
            status='REVIEW_MATCH' if flags['vanilla'] else 'REVIEW_COMPATIBILITY'
        elif ident=='expo':
            status='REVIEW_MATCH' if flags['react'] else 'REVIEW_COMPATIBILITY' if not lower else 'STACK_CHANGE_REQUIRED'
        elif ident=='flutter':
            status='REVIEW_MATCH' if flags['flutter'] else 'REVIEW_COMPATIBILITY' if not lower else 'STACK_CHANGE_REQUIRED'
        elif ident=='jetpack-compose':
            status='REVIEW_MATCH' if flags['kotlin'] else 'REVIEW_COMPATIBILITY' if not lower else 'STACK_CHANGE_REQUIRED'
        elif ident=='swiftui':
            status='REVIEW_MATCH' if flags['swift'] else 'REVIEW_COMPATIBILITY' if not lower else 'STACK_CHANGE_REQUIRED'
        else:
            status='OPTIONAL_TOOL_REQUIRES_HOST_PERMISSION'
        if preference=='custom' and kind in {'UI components','UI primitives'}:
            why+=' Use as a customizable accessibility foundation only if design constraints permit.'
        result.append({'id':ident,'kind':kind,'official_url':url,'status':status,'reason':why})
    result.sort(key=lambda v:({'REVIEW_MATCH':0,'REVIEW_COMPATIBILITY':1,'OPTIONAL_TOOL_REQUIRES_HOST_PERMISSION':2,
                               'STACK_CHANGE_REQUIRED':3,'INCOMPATIBLE_STACK':4}[v['status']],v['id']))
    if product_type in {'mobile-app','desktop-app'}:
        profile='native'
    elif product_type in {'cli','sdk-library','plugin-mcp','api-service','data-automation'}:profile='library'
    elif product_type=='os-platform':profile='platform'
    else:profile='web'
    required_question='Which target platform and native capabilities are required?' if product_type=='mobile-app' else (
        'Which runtime compatibility and public API contract must be supported?' if profile=='library'
        else 'Is this a kernel, distribution, desktop shell or platform SDK?' if profile=='platform'
        else 'Do you want existing-library components customized, or entirely custom components with the same accessibility requirements?')
    return {'product_type':product_type,'platforms':sorted(wants),'workflow_profile':profile,
            'recommended_stages':list(FLOWS[profile]),'initial_question':required_question,
            'component_preference':preference,
            'reuse_policy': [
                'Inspect existing project components, tokens, icons and approved design decisions first',
                'Prefer existing tested components and already approved dependencies',
                'Review compatible official registries and version-pinned sources when there is a real gap',
                'Create a custom component when requested or justified, with interaction and accessibility tests',
            ],
            'source_review_requirements': ['project_fit', 'version_or_commit', 'license',
                                           'maintenance', 'security', 'accessibility',
                                           'integration_cost', 'owner_approval'],
            'new_project_design_order': ([
                'Clarify product goal, users, platform and consequential constraints',
                'Approve a brief before imposing a design or component framework',
                'Research and compare visual directions, source components and project conventions',
                'Approve a design direction, then create or update a design contract if useful',
                'Plan implementation and independently verify all relevant rendered screens and states',
            ] if product_type in {'website','web-app','mobile-app','desktop-app','game'} else []),
            'design_md_required_at_project_start': False,
            'external_sources_installed': False,
            'candidates':result[:12],  # bounded, retains legacy candidates after optional sources
            'custom_component_allowed':True,
            'warning':'Recommendations are read-only research pointers, not verified installed components or permission to install.'}


def review_component_source(snapshot):
    """Validate a host-collected source claim; never fetch or attest registry data."""
    if not isinstance(snapshot, dict) or len(snapshot) > 12:
        raise ValueError("Source snapshot must be a bounded object")
    if any(not isinstance(k, str) or len(k) > 80 for k in snapshot):
        raise ValueError("Invalid source snapshot fields")
    ident = snapshot.get("source_id")
    if not isinstance(ident, str) or not 1 <= len(ident) <= 70:
        raise ValueError("source_id is required")
    known = next(((key, kind, platform, stacks, url) for
                  key, kind, platform, stacks, url, why in CATALOG if key == ident), None)
    base = {"source_id": ident, "source_data_untrusted": True,
            "provenance_independently_verified": False,
            "license_independently_verified": False, "registry_fetched_by_orbit": False,
            "dependency_installed": False, "selection_applied": False,
            "host_review_required": True}
    if known is None:
        return {**base, "status": "HOLD_UNCATALOGED_SOURCE",
                "next": "Research source provenance, license and framework compatibility before proposing addition."}
    url = snapshot.get("url")
    if not isinstance(url, str) or url.rstrip("/") != known[4].rstrip("/"):
        return {**base, "status": "HOLD_SOURCE_URL_MISMATCH",
                "expected_official_url": known[4]}
    fields = ("version_or_commit", "license", "compatibility", "source_evidence")
    missing = [field for field in fields if
               not isinstance(snapshot.get(field), str) or
               not 3 <= len(snapshot[field].strip()) <= 180]
    if missing:
        return {**base, "status": "HOLD_MISSING_SOURCE_CLAIMS", "missing_fields": missing,
                "official_url": known[4]}
    if snapshot["version_or_commit"].strip().lower() in {
            "latest", "main", "master", "head", "unknown", "unspecified", "current"}:
        return {**base, "status": "HOLD_UNPINNED_SOURCE", "official_url": known[4]}
    if snapshot["license"].strip().lower() in {"unknown", "unspecified", "tbd"}:
        return {**base, "status": "HOLD_UNCLEAR_LICENSE", "official_url": known[4]}
    if snapshot["compatibility"] not in {"compatible", "incompatible", "unknown"}:
        raise ValueError("Unsupported compatibility claim")
    if snapshot["compatibility"] == "incompatible":
        return {**base, "status": "HOLD_INCOMPATIBLE_SOURCE", "official_url": known[4]}
    if snapshot["compatibility"] == "unknown":
        return {**base, "status": "HOLD_COMPATIBILITY_REVIEW", "official_url": known[4]}
    return {**base, "status": "REVIEW_SOURCE_CLAIMS",
            "official_url": known[4],
            "claims": {k: snapshot[k] for k in fields},
            "next": "Verify the pinned source, license, maintenance, security and accessibility against trusted official documentation; then request separate dependency approval."}


def adaptive_execution_preview(model_recommendation, complexity, evidence):
    """Opt-in, deterministic routing *advice*; never a model or agent invocation.

    The host may report hints, but its model list, validation claims, reviews
    and permission status remain untrusted until the real host verifies them.
    This function cannot approve or retry a denied tool, attest test results,
    roll back workspace edits, or cross provider/account boundaries.
    """
    if not isinstance(evidence, dict):
        raise ValueError('execution_review must be an object')
    allowed = {'validation', 'host_permission_denied', 'side_effects_pending',
               'reviewer_available'}
    if set(evidence) - allowed:
        raise ValueError('Unsupported execution_review field')
    validation = evidence.get('validation', 'NOT_RUN')
    if validation not in ('NOT_RUN', 'PASS', 'FAIL', 'BLOCKED'):
        raise ValueError('Invalid execution_review validation')
    for field in allowed - {'validation'}:
        if field in evidence and type(evidence[field]) is not bool:
            raise ValueError(field + ' must be boolean')
    denied = evidence.get('host_permission_denied', False)
    pending = evidence.get('side_effects_pending', False)
    reviewer = evidence.get('reviewer_available', False)
    task = model_recommendation['task']
    high_risk = task in ('security', 'architecture') or complexity == 'high-assurance'

    if denied:
        status, pattern, next_step = (
            'HOLD_HOST_PERMISSION_DENIED', 'none',
            'Stop. A caller hint cannot reauthorize a denied host action; require a fresh owner-host decision.')
    elif pending:
        status, pattern, next_step = (
            'HOLD_UNRECONCILED_WORKSPACE_EDITS', 'none',
            'Inspect the actual diff, working tree and rollback/recovery before routing again.')
    elif model_recommendation['selection_status'] == 'REQUIRES_MODEL_QUALITY_REVIEW':
        status, pattern, next_step = (
            'HOLD_MODEL_QUALITY_REVIEW', 'none',
            'Inspect host-provided model capabilities and obtain an approved host-level choice.')
    elif validation == 'BLOCKED':
        status, pattern, next_step = (
            'HOLD_VALIDATION_BLOCKED', 'none',
            'Resolve the real test or host blocker; do not retry via a different provider.')
    elif validation == 'FAIL':
        status, pattern, next_step = (
            'CASCADE_REWORK_CANDIDATE' if reviewer else 'REWORK_REQUIRED',
            'cascade' if reviewer else 'none',
            'Inspect failing tests and current edits; a possible reviewer escalation requires separately authorized host execution and a fresh test.')
    elif high_risk:
        status, pattern, next_step = (
            ('CRITIQUE_REVIEW_CANDIDATE', 'critique',
             'Request independent scoped critique through verified host tools, then verify the real diff and tests.')
            if reviewer else
            ('HOLD_INDEPENDENT_REVIEW_REQUIRED', 'none',
             'High-risk work needs an independently available and authorized review path.'))
    elif task in ('implementation', 'qa', 'review') and validation == 'NOT_RUN':
        status, pattern, next_step = (
            'HOLD_VALIDATION_REQUIRED', 'none',
            'Run appropriate real host tests/review before accepting or escalating work.')
    else:
        status, pattern, next_step = (
            'SINGLE_BASELINE_CANDIDATE', 'single',
            'Continue with the existing approved host session; confirm actual test evidence and permission scope.')

    return {
        'status': status,
        'suggested_pattern': pattern,
        'next_step': next_step,
        'model_suggestion': model_recommendation['recommended_model'],
        'reviewer_available_caller_reported': reviewer,
        'validation_caller_reported': validation,
        'risk_requires_independent_review': high_risk,
        'preview_only': True,
        'host_approval_verified': False,
        'test_evidence_verified': False,
        'reviewer_independence_verified': False,
        'cost_or_cache_verified': False,
        'additional_model_calls_made': 0,
        'model_switched': False,
        'agent_spawned': False,
        'provider_fallback_attempted': False,
        'workspace_edits_reverted': False,
        'source': 'Orbit original opt-in routing pilot; not GitHub Copilot Fusion',
    }
