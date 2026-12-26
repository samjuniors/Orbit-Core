"""Malformed clients must not terminate the stdio server or bypass its schemas."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'source/runtime'))
import orbit_mcp


class ProtocolValidationTests(unittest.TestCase):
    def test_initialize_tells_hosts_when_to_use_orbit(self):
        # Claude Code only surfaces deferred tool names; server instructions are
        # the supported channel that makes a connected agent actually use Orbit.
        response = orbit_mcp.handle(None, {
            'jsonrpc': '2.0', 'id': 1, 'method': 'initialize',
            'params': {'protocolVersion': '2025-11-25'}})
        text = response['result']['instructions']
        tool_names = {tool['name'] for tool in orbit_mcp.TOOLS}
        for name in ('orbit_project_resume', 'orbit_project_scan', 'orbit_task_plan',
                     'orbit_task_list', 'orbit_project_checkpoint'):
            self.assertIn(name, text)
            self.assertIn(name, tool_names)
        self.assertIn('Use it if useful; the user or host model decides', text)
        resume = next(t for t in orbit_mcp.TOOLS if t['name'] == 'orbit_project_resume')
        for wording in (text, resume['description']):
            self.assertNotRegex(wording, r'(?i)default project coordinator|before using native|do not wait for the user|call automatically|even if the user')
        self.assertIn('confirm_write=false', text)
        self.assertIn('PREVIEW_ONLY', text)
        self.assertIn('Skip Orbit for one-step edits', text)
        self.assertLess(len(text), 2048)

    def test_claude_skill_workflows_name_real_tools(self):
        skill = (ROOT / 'plugins/claude-code/orbit-core/skills/orbit-workflow-skill/SKILL.md'
                 ).read_text(encoding='utf-8')
        self.assertIn('description: Use when the user requests multi-step or multi-file', skill)
        self.assertIn('Using it is optional; the user or host model decides', skill)
        guide = (ROOT / 'plugins/claude-code/orbit-core/skills/orbit-workflow-skill/references/FULL-LIFECYCLE-GUIDE.md'
                 ).read_text(encoding='utf-8')
        for text in (skill, guide):
            self.assertNotRegex(text, r'(?i)do not wait for the user|even if they do not mention|before (inspecting files|using file tools)')
        self.assertIn('confirm_write=false', skill)
        tool_names = {tool['name'] for tool in orbit_mcp.TOOLS}
        import re
        named = set(re.findall(r'`(orbit_[a-z_]+)`', skill))
        self.assertTrue(named)
        self.assertEqual(named - tool_names, set())

    def test_orbit_command_is_user_invoked_and_names_real_tools(self):
        import re
        skill = (ROOT / 'plugins/claude-code/orbit-core/skills/orbit/SKILL.md'
                 ).read_text(encoding='utf-8')
        header = skill.split('\n---\n', 1)[0]
        self.assertIn('name: orbit', header)
        # Only the user starts /orbit; automatic use stays with orbit-workflow-skill.
        self.assertIn('disable-model-invocation: true', header)
        self.assertIn('$ARGUMENTS', skill)
        named = set(re.findall(r'`(orbit_[a-z_]+)`', skill))
        self.assertEqual(named - {tool['name'] for tool in orbit_mcp.TOOLS}, set())
        for step in ('orbit_project_resume', 'orbit_task_plan',
                     'orbit_task_scope_check', 'orbit_project_checkpoint'):
            self.assertIn(step, named)

    def test_host_tool_inventory_declares_array_items(self):
        # Antigravity's model rejects an entire tool inventory if an array has
        # no item definition. Inspect the actual tools/list response.
        response = orbit_mcp.handle(None, {
            'jsonrpc': '2.0', 'id': 1, 'method': 'tools/list'})
        tools = response['result']['tools']
        pending = [(tool['name'], tool['inputSchema']) for tool in tools]
        while pending:
            path, spec = pending.pop()
            if spec.get('type') == 'array':
                self.assertIsInstance(spec.get('items'), dict, path)
                pending.append((path + '[]', spec['items']))
            pending.extend((f'{path}.{key}', child)
                           for key, child in spec.get('properties', {}).items())
        intake = next(tool for tool in tools if tool['name'] == 'orbit_intake_propose')
        questions = intake['inputSchema']['properties']['questions']
        self.assertEqual(set(questions['items']['required']),
                         {'id', 'prompt', 'options', 'recommended'})
        orbit_mcp.validate_value([{
            'id': 'scope', 'prompt': 'What should we build?',
            'options': ['Small fixture', 'Larger fixture'], 'recommended': 'Small fixture',
        }], questions)
        with self.assertRaises(ValueError):
            orbit_mcp.validate_value(['untyped question'], questions)

    def test_published_desktop_bundle_is_valid_without_repacking(self):
        # Published .mcpb remains immutable while branch source advances.
        # Release packaging requires scripts/check_version.py --strict-bundle.
        import zipfile
        version = (ROOT / 'VERSION').read_text().strip()
        bundle_path = ROOT / f'ORBIT-Claude-Desktop-v{version}.mcpb'
        if not bundle_path.exists():
            import scripts.prepare_release_candidate as prep
            prep.prepare(ROOT)
        with zipfile.ZipFile(bundle_path) as bundle:
            manifest = json.loads(bundle.read('manifest.json'))
            self.assertEqual(manifest['version'], version)
            # A published bundle is immutable while this development
            # branch advances. Validate its own packaged runtime inventory,
            # then compile current source separately; do not require unreleased
            # modules to appear in an already-published artifact.
            packaged = sorted(name for name in bundle.namelist()
                              if name.startswith('server/') and name.endswith('.py'))
            self.assertIn('server/orbit_mcp.py', packaged)
            self.assertIn('server/orbit_tasks.py', packaged)
            for name in packaged:
                with self.subTest(packaged_runtime=name):
                    compile(bundle.read(name), name, 'exec')
            for source in sorted((ROOT / 'source/runtime').glob('*.py')):
                with self.subTest(current_source=source.name):
                    compile(source.read_bytes(), str(source), 'exec')

    def test_initialize_rejects_invalid_params(self):
        for params in (None, [], 'text', {'protocolVersion': []}):
            with self.subTest(params=params):
                result = orbit_mcp.handle(None, {
                    'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': params})
                self.assertEqual(result['error']['code'], -32602)

    def test_schema_rejects_array_limits_and_item_types(self):
        base = {'project_root': '/tmp/demo', 'project': 'demo',
                'build_id': 'demo', 'preview_id': 'demo'}
        for actions in ([{}] * 21, ['not an object'], 'not an array'):
            with self.subTest(actions=actions), self.assertRaises(ValueError):
                orbit_mcp.validate('orbit_browser_qa', {**base, 'actions': actions})
        orbit_mcp.validate('orbit_browser_qa', {**base, 'actions': []})
        with self.assertRaises(ValueError):
            orbit_mcp.validate('orbit_capability_select', {
                'project_root': '/tmp/demo', 'objective': 'test', 'host_tools': [1]})

    def test_schema_rejects_objects_booleans_and_unknown_properties(self):
        base = {'project_root': '/tmp/demo', 'project': 'demo',
                'expected_revision': 1, 'answers': {},
                'answer_source': 'user_choices', 'user_reference': 'user chose options'}
        for changed in ({'answers': []}, {'expected_revision': True},
                        {'confirm_write': 1}, {'extra': 'unknown'}):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                orbit_mcp.validate('orbit_intake_approve', {**base, **changed})
        orbit_mcp.validate('orbit_intake_approve', base)
        with self.assertRaises(ValueError):
            orbit_mcp.validate([], {})

    def test_stdio_survives_malformed_and_oversized_frames(self):
        frames = [
            b'{"jsonrpc":"2.0","id":1,"method":"initialize","params":null}\n',
            b'{"jsonrpc":"2.0","id":2,"method":"initialize","params":[]}\n',
            b'x' * (orbit_mcp.MAX_REQUEST_BYTES * 3) + b'\n',
            b'[' * 2000 + b'0' + b']' * 2000 + b'\n',
            b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n',
            b'{"jsonrpc":"2.0","id":3,"method":"ping"}\n',
            b'{"jsonrpc":"2.0","id":4,"method":"tools/list"}\n',
        ]
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, str(ROOT / 'source/runtime/orbit_mcp.py')],
                input=b''.join(frames), capture_output=True, timeout=10,
                env={**os.environ, 'ORBIT_LOCAL_DB': str(Path(tmp) / 'memory.sqlite3')})
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        replies = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(len(replies), 6)
        self.assertEqual([r['error']['code'] for r in replies[:3]],
                         [-32602, -32602, -32600])
        # JSON decoder depth limits vary across Python builds. Either a rejected
        # parse or a successfully decoded non-object must leave the server alive.
        self.assertIn(replies[3]['error']['code'], (-32600, -32700))
        self.assertEqual(replies[4], {'jsonrpc': '2.0', 'id': 3, 'result': {}})
        self.assertEqual(len(replies[5]['result']['tools']), len(orbit_mcp.TOOLS))

    def test_reader_requests_only_bounded_chunks(self):
        from unittest.mock import patch

        class BoundedInput(io.BytesIO):
            def readline(self, size=-1):
                if size != orbit_mcp.MAX_REQUEST_BYTES + 1:
                    raise AssertionError('Unbounded frame read')
                return super().readline(size)

        from types import SimpleNamespace
        stream = BoundedInput(b'x' * (orbit_mcp.MAX_REQUEST_BYTES * 2) + b'\n'
                              b'{"jsonrpc":"2.0","id":8,"method":"ping"}\n')
        output = io.StringIO()
        with patch('orbit_mcp.db_connect') as connect, \
                patch('orbit_mcp.sys.stdin', SimpleNamespace(buffer=stream)), \
                patch('orbit_mcp.sys.stdout', output):
            orbit_mcp.main()
            connect.return_value.close.assert_called_once()
        replies = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual(len(replies), 2)
        self.assertEqual(replies[1]['id'], 8)


if __name__ == '__main__':
    unittest.main()
