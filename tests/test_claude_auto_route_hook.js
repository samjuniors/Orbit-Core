"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");

const hookPath = path.resolve(__dirname, "../source/claude-code/hooks/orbit-auto-route.js");
const { findProjectRoot, shouldInject, makeHookOutput } = require(hookPath);

function withProject(callback) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "orbit-auto-route-"));
  fs.mkdirSync(path.join(root, ".git"));
  try {
    callback(root);
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
}

test("routes multi-file feature work through Orbit", () => {
  assert.equal(
    shouldInject("Add a configuration module, add unit tests, and update README docs.", true),
    true,
  );
});

test("routes multi-step debugging and project resume through Orbit", () => {
  assert.equal(shouldInject("Debug the failing tests and fix the traceback.", true), true);
  assert.equal(shouldInject("Continue.", true), true);
});

test("routes a new project or new app request even before project markers exist", () => {
  assert.equal(shouldInject("Start a new project.", true), true);
  assert.equal(shouldInject("Create a new app.", true), true);
});

test("honors explicit Orbit opt-outs", () => {
  assert.equal(shouldInject("Don't use Orbit; fix the failing tests.", true), false);
  assert.equal(shouldInject("Skip Orbit and refactor the module with tests.", true), false);
  assert.equal(shouldInject("Fix the failing tests without Orbit.", true), false);
  assert.equal(shouldInject("No Orbit: update README docs.", true), false);
});

test("skips one-file edits and factual questions", () => {
  assert.equal(shouldInject("Fix a typo in README.", true), false);
  assert.equal(shouldInject("Change the greeting string in cli.py.", true), false);
  assert.equal(shouldInject("What does the CLI entry point do?", true), false);
  assert.equal(shouldInject("How do I add a config file?", true), false);
});

test("adds context when starting a new project or app in an empty folder", () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "orbit-new-project-"));
  try {
    for (const prompt of ["Start a new project.", "Create a new app."]) {
      const output = makeHookOutput({ cwd: root, prompt });
      assert.ok(output);
      assert.match(output.hookSpecificOutput.additionalContext, /orbit_project_resume/);
      assert.match(output.hookSpecificOutput.additionalContext, /compact=true/);
      assert.ok(output.hookSpecificOutput.additionalContext.includes(root));
    }
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

test("disambiguates project keys for directories with the same basename", () => {
  const parent = fs.mkdtempSync(path.join(os.tmpdir(), "orbit-same-name-"));
  const a = path.join(parent, "a", "api");
  const b = path.join(parent, "b", "api");
  fs.mkdirSync(path.join(a, ".git"), { recursive: true });
  fs.mkdirSync(path.join(b, ".git"), { recursive: true });
  try {
    const outA = makeHookOutput({ cwd: a, prompt: "Add an API feature and tests." });
    const outB = makeHookOutput({ cwd: b, prompt: "Add an API feature and tests." });
    const keyA = outA.hookSpecificOutput.additionalContext.match(/project key is ([^\s.]+)/)[1];
    const keyB = outB.hookSpecificOutput.additionalContext.match(/project key is ([^\s.]+)/)[1];
    assert.notEqual(keyA, keyB);
    assert.match(keyA, /^api-[0-9a-f]{8}$/);
    assert.match(keyB, /^api-[0-9a-f]{8}$/);
  } finally {
    fs.rmSync(parent, { recursive: true, force: true });
  }
});

test("finds the nearest project root", () => {
  withProject((root) => {
    const nested = path.join(root, "src", "package");
    fs.mkdirSync(nested, { recursive: true });
    assert.equal(findProjectRoot(nested), root);
  });
});

test("adds project-scoped context without running tools or writing files", () => {
  withProject((root) => {
    const output = makeHookOutput({
      cwd: root,
      prompt: "Implement a multi-file feature with tests and update README.",
    });
    assert.equal(output.hookSpecificOutput.hookEventName, "UserPromptSubmit");
    assert.match(output.hookSpecificOutput.additionalContext, /orbit_project_resume/);
    assert.match(output.hookSpecificOutput.additionalContext, /orbit_project_scan/);
    assert.match(output.hookSpecificOutput.additionalContext, /orbit_task_plan/);
    assert.match(output.hookSpecificOutput.additionalContext, /confirm_write=false/);
    assert.match(output.hookSpecificOutput.additionalContext, /ToolSearch/);
    assert.ok(output.hookSpecificOutput.additionalContext.includes(root));
  });
});

test("does not inject into subagent prompts", () => {
  withProject((root) => {
    assert.equal(makeHookOutput({
      cwd: root,
      agent_id: "subagent-1",
      prompt: "Implement a multi-file feature with tests.",
    }), null);
  });
});

test("command hook emits valid UserPromptSubmit JSON", () => {
  withProject((root) => {
    const result = spawnSync(process.execPath, [hookPath], {
      input: JSON.stringify({
        cwd: root,
        hook_event_name: "UserPromptSubmit",
        prompt: "Add a feature, test it, and update README.",
      }),
      encoding: "utf8",
    });
    assert.equal(result.status, 0, result.stderr);
    const output = JSON.parse(result.stdout);
    assert.equal(output.hookSpecificOutput.hookEventName, "UserPromptSubmit");
    assert.match(output.hookSpecificOutput.additionalContext, /Orbit Core is connected/);
  });
});
