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

test("routes a new project request even before project markers exist", () => {
  assert.equal(shouldInject("Start a new project.", true), true);
});

test("skips one-file edits and factual questions", () => {
  assert.equal(shouldInject("Fix a typo in README.", true), false);
  assert.equal(shouldInject("Change the greeting string in cli.py.", true), false);
  assert.equal(shouldInject("What does the CLI entry point do?", true), false);
  assert.equal(shouldInject("How do I add a config file?", true), false);
});

test("adds context when starting a new project in an empty folder", () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "orbit-new-project-"));
  try {
    const output = makeHookOutput({ cwd: root, prompt: "Start a new project." });
    assert.ok(output);
    assert.match(output.hookSpecificOutput.additionalContext, /orbit_project_resume/);
    assert.ok(output.hookSpecificOutput.additionalContext.includes(root));
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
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
