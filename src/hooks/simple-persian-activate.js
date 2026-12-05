#!/usr/bin/env node

const fs = require('node:fs');
const path = require('node:path');

// Claude Code caps hook stdout at 10,000 characters. Anything above that is
// written to a file and replaced by a preview, which defeats the hook.
const MAX_CHARS = 9500;

const FALLBACK_CONTEXT = `SIMPLE PERSIAN SKILL ACTIVE AUTOMATICALLY

Apply Simple Persian writing rules whenever writing, rewriting, or replying in Persian. Do not change the language of non-Persian conversations. Use short sentences, active voice, standard Persian orthography (ZWNJ, ی/ک, Persian punctuation), one term for one meaning, and conditions before commands. Do not change code, identifiers, commands, or quoted errors.`;

const HEADER = [
  'SIMPLE PERSIAN SKILL ACTIVE AUTOMATICALLY',
  '',
  'Follow these writing rules whenever you write, rewrite, or reply in Persian, without waiting for the user to name the skill. Do not change the language of non-Persian conversations. The full skill, with the rule catalog and check mode, is at skills/simple-persian/SKILL.md in this plugin. Read it for a compliance check or for strict mode.',
  '',
].join('\n');

function candidates(pluginRoot, hookDirectory, relative) {
  const roots = [];
  if (pluginRoot) {
    roots.push(pluginRoot);
  }
  roots.push(path.join(hookDirectory, '..', '..'), path.join(hookDirectory, '..'));
  return roots.map((root) => path.join(root, ...relative));
}

function promptCandidates(pluginRoot, hookDirectory) {
  return candidates(pluginRoot, hookDirectory, ['prompts', 'system-prompt.md']);
}

function readFirstFile(list) {
  for (const candidate of list) {
    try {
      return fs.readFileSync(candidate, 'utf8');
    } catch (error) {
      // Missing, unreadable, or a directory: try the next candidate.
    }
  }
  return '';
}

function stripFrontmatter(content) {
  return content.replace(/^---\r?\n[\s\S]*?\r?\n---\r?\n?/, '');
}

// prompts/system-prompt.md is a page for people: a title, a paragraph that says
// where to paste the block, the rule block between two "---" lines, then a
// word-budget variant. The model gets the fenced block only.
function ruleBlock(content) {
  const fence = /^---[ \t]*\r?$/m;
  const first = content.search(fence);
  if (first === -1) {
    return content;
  }
  const rest = content.slice(first).replace(fence, '');
  const second = rest.search(fence);
  return second === -1 ? rest : rest.slice(0, second);
}

function compactBlock(content) {
  const m = content.match(/^##\s+Word-budget[^\r\n]*\r?\n([\s\S]*)$/m);
  if (!m) {
    return '';
  }
  const lines = [];
  for (const line of m[1].split(/\r?\n/)) {
    const trimmed = line.trim();
    if (trimmed.startsWith('>')) {
      lines.push(trimmed.replace(/^>\s?/, ''));
    } else if (lines.length > 0 && trimmed === '') {
      break;
    }
  }
  return lines.join('\n').trim();
}

function isCompactEnv(env = process.env) {
  const raw = String(env.SIMPLE_PERSIAN_COMPACT || '').trim().toLowerCase();
  return raw === '1' || raw === 'true' || raw === 'yes';
}

function buildContext(promptText, options = {}) {
  if (!promptText) {
    return FALLBACK_CONTEXT;
  }
  const stripped = stripFrontmatter(promptText);
  let body = '';
  if (options.compact) {
    body = compactBlock(stripped);
  }
  if (!body) {
    body = ruleBlock(stripped).trim();
  }
  const out = HEADER + body;
  if (out.length > MAX_CHARS) {
    process.stderr.write(`simple-persian hook: payload is ${out.length} characters, over the ${MAX_CHARS} cap; sending the fallback ruleset\n`);
    return FALLBACK_CONTEXT;
  }
  return out;
}

function main() {
  const pluginRoot = process.env.PLUGIN_ROOT || process.env.CLAUDE_PLUGIN_ROOT;
  const promptText = readFirstFile(promptCandidates(pluginRoot, __dirname));
  process.stdout.write(buildContext(promptText, { compact: isCompactEnv(process.env) }));
}

if (require.main === module) {
  main();
}

module.exports = {
  FALLBACK_CONTEXT,
  MAX_CHARS,
  buildContext,
  compactBlock,
  isCompactEnv,
  promptCandidates,
  readFirstFile,
  ruleBlock,
  stripFrontmatter,
};
