"""Verify Orbit Core's single ZIP with host-specific plugin formats."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path
from scripts.build_plugin_suite import CLAUDE_CODE_PLUGIN_DIR, claude_code_files, entries

ROOT = Path(__file__).resolve().parents[1]

class SuiteTests(unittest.TestCase):
    def test_host_layout(self):
        files = entries(ROOT)
        self.assertIn('orbit-core-suite/Orbit Setup.cmd', files)
        self.assertIn('orbit-core-suite/source/windows/orbit_setup_launcher.ps1', files)
        for host, manifest in [('antigravity','mcp_config.json'), ('codex','mcp.json'), ('claude-code','.mcp.json')]:
            prefix = f'orbit-core-suite/{host}/orbit-core/'
            self.assertIn(prefix + manifest, files)
            self.assertIn(prefix + 'runtime/orbit_mcp.py', files)
            self.assertIn(prefix + 'skills/orbit-workflow-skill/SKILL.md', files)
        claude_prefix = 'orbit-core-suite/claude-code/orbit-core/'
        self.assertIn(claude_prefix + 'runtime/orbit-launcher.js', files)
        self.assertIn(claude_prefix + 'hooks/hooks.json', files)
        self.assertIn(claude_prefix + 'hooks/orbit-auto-route.js', files)
        self.assertNotIn('orbit-core-suite/deepseek-harness', files)

    def test_committed_claude_code_plugin_matches_source(self):
        # Regenerate with: python scripts/build_plugin_suite.py --sync-claude-code
        target = ROOT / CLAUDE_CODE_PLUGIN_DIR
        desired = claude_code_files(ROOT)
        committed = {p.relative_to(target).as_posix(): p.read_bytes()
                     for p in target.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
        self.assertEqual(sorted(committed), sorted(desired))
        for name, blob in desired.items():
            self.assertEqual(committed[name], blob, name)

    def test_claude_code_readme_has_exact_marketplace_install_and_safety_notes(self):
        readme = claude_code_files(ROOT)["README.md"].decode("utf-8")
        self.assertIn(
            "/plugin install orbit-core --marketplace samjuniors/Orbit-Core",
            readme)
        self.assertIn("local MCP server", readme)
        self.assertIn("default `UserPromptSubmit` router", readme)
        self.assertIn("does not read source files, call MCP tools", readme)
        self.assertIn("--permission-mode auto", readme)
        self.assertIn("does not require a human prompt", readme)
        self.assertIn("optional lifecycle-hook", readme)
        self.assertIn("Node.js 18 or later", readme)
        self.assertIn("rejects the Microsoft Store execution alias", readme)
        self.assertIn("relative to the host's current working directory", readme)
        self.assertIn("Model requests follow the provider", readme)

    def test_marketplace_points_at_committed_plugin(self):
        market = json.loads((ROOT / '.claude-plugin/marketplace.json').read_text(encoding='utf-8'))
        self.assertEqual(market['name'], 'orbit-core')
        self.assertEqual(market['owner']['name'], 'Samjuniors')
        self.assertEqual(market['owner']['url'], 'https://github.com/samjuniors')
        [entry] = market['plugins']
        self.assertEqual(entry['displayName'], 'Orbit Core')
        self.assertEqual(entry['author'], {
            'name': 'Samjuniors', 'url': 'https://github.com/samjuniors'})
        self.assertEqual(entry['homepage'], 'https://github.com/samjuniors/Orbit-Core')
        self.assertEqual(entry['repository'], 'https://github.com/samjuniors/Orbit-Core')
        self.assertEqual(entry['license'], 'MIT')
        self.assertEqual(entry['source'], './' + CLAUDE_CODE_PLUGIN_DIR.as_posix())
        plugin = json.loads((ROOT / CLAUDE_CODE_PLUGIN_DIR / '.claude-plugin/plugin.json')
                            .read_text(encoding='utf-8'))
        self.assertEqual(plugin['name'], entry['name'])
        self.assertEqual(plugin['displayName'], 'Orbit Core')
        self.assertEqual(plugin['author'], {
            'name': 'Samjuniors', 'url': 'https://github.com/samjuniors'})
        self.assertEqual(plugin['version'], (ROOT / 'VERSION').read_text().strip())
        # Windows Store `python` alias closes stdio before the server starts; ORBIT_PYTHON overrides it.
        mcp = json.loads((ROOT / CLAUDE_CODE_PLUGIN_DIR / '.mcp.json').read_text(encoding='utf-8'))
        server = mcp['mcpServers']['orbit-core-mcp']
        self.assertEqual(server['command'], 'node')
        self.assertEqual(server['args'], [
            '${CLAUDE_PLUGIN_ROOT}/runtime/orbit-launcher.js',
            '${CLAUDE_PLUGIN_ROOT}/runtime/orbit_mcp.py',
        ])
        self.assertEqual(server['env']['ORBIT_UPDATE_AUTO_CHECK'], '0')

    def test_directory_privacy_policy_and_three_prompt_examples(self):
        policy = (ROOT / "PRIVACY.md").read_text(encoding="utf-8")
        self.assertIn("does not query Claude memory", policy)
        self.assertIn("ORBIT_LOCAL_DB", policy)
        self.assertIn("GitHub Releases metadata", policy)
        self.assertIn("not an operating-system security sandbox", policy)
        readme = claude_code_files(ROOT)["README.md"].decode("utf-8")
        self.assertIn("## Example prompts", readme)
        self.assertGreaterEqual(readme.count('Use Orbit Core'), 2)
        self.assertIn("Prepare an Orbit checkpoint", readme)

    def test_claude_code_prompt_router_is_context_only(self):
        files = claude_code_files(ROOT)
        config = json.loads(files["hooks/hooks.json"].decode("utf-8"))
        self.assertEqual(set(config["hooks"]), {"UserPromptSubmit", "SessionStart"})
        [group] = config["hooks"]["UserPromptSubmit"]
        [handler] = group["hooks"]
        self.assertEqual(handler["type"], "command")
        self.assertEqual(handler["command"], "node")
        self.assertEqual(handler["args"], [
            "${CLAUDE_PLUGIN_ROOT}/hooks/orbit-auto-route.js",
        ])
        self.assertEqual(handler["timeout"], 3)
        self.assertIn("hooks/orbit-auto-route.js", files)
        optional = json.loads(files["hooks/optional/orbit-lifecycle.hooks.json"].decode("utf-8"))
        for groups in optional["hooks"].values():
            for optional_group in groups:
                for optional_handler in optional_group["hooks"]:
                    self.assertEqual(optional_handler["command"], "node")
                    self.assertEqual(optional_handler["args"][0],
                                     "${CLAUDE_PLUGIN_ROOT}/runtime/orbit-launcher.js")
        self.assertNotIn("PreToolUse", config["hooks"])
        self.assertNotIn("Stop", config["hooks"])
        [start] = config["hooks"]["SessionStart"]
        [start_handler] = start["hooks"]
        self.assertEqual(start_handler["args"], ["${CLAUDE_PLUGIN_ROOT}/hooks/orbit-session-hook.js"])
        self.assertIn("hooks/orbit-session-hook.js", files)
        self.assertIn("runtime/orbit_session_hook.py", files)

    def test_claude_auto_route_hook_node_tests(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is not available in this test environment")
        result = subprocess.run(
            [node, "--test", str(ROOT / "tests" / "test_claude_auto_route_hook.js")],
            capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_claude_session_hook_node_tests(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is not available in this test environment")
        result = subprocess.run(
            [node, "--test", str(ROOT / "tests" / "test_claude_session_hook.js")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_claude_python_launcher_node_tests(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is not available in this test environment")
        result = subprocess.run(
            [node, "--test", str(ROOT / "tests" / "test_claude_python_launcher.js")],
            capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_claude_code_agents_keep_tool_allowlists_and_canonical_mcp_names(self):
        agents = {n: b.decode('utf-8') for n, b in claude_code_files(ROOT).items()
                  if n.startswith('agents/')}
        self.assertTrue(agents)
        for name, text in agents.items():
            header = text.split('\n---\n', 1)[0]
            tools = [line for line in header.splitlines() if line.startswith('tools: ')]
            self.assertEqual(len(tools), 1, name)
            self.assertNotIn('orbit-lead-agent_', text, name)
        for role in ('orbit-research-agent', 'orbit-reviewer-agent', 'orbit-security-agent'):
            self.assertIn('\ntools: Read, Grep, Glob\n', agents[f'agents/{role}.md'])
        self.assertIn('`orbit_capability_select`', agents['agents/orbit-architect-agent.md'])
        # Implementer roles must be able to create files and run checks.
        for role in ('software-engineer', 'backend', 'frontend', 'data', 'devops',
                     'integrator', 'qa'):
            line = next(l for l in agents[f'agents/orbit-{role}-agent.md'].splitlines()
                        if l.startswith('tools: '))
            self.assertTrue({'Edit', 'Write', 'Bash'} <= set(line[7:].split(', ')), role)

    def test_claude_code_plugin_has_directory_listing_metadata(self):
        files = claude_code_files(ROOT)
        meta = json.loads(files['.claude-plugin/plugin.json'])
        self.assertTrue(files[meta['icon'].removeprefix('./')].startswith(b'\x89PNG'))
        for key in ('documentationUrl', 'supportUrl', 'privacyPolicyUrl'):
            self.assertTrue(meta[key].startswith('https://'), key)
        self.assertEqual(meta['network'], {'hosts': ['api.github.com']})
        self.assertTrue(meta['privacyPolicyUrl'].endswith('/PRIVACY.md'))
        self.assertTrue((ROOT / 'PRIVACY.md').is_file())

if __name__ == '__main__':
    unittest.main()
