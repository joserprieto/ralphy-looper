/**
 * Configuration for commit-and-tag-version (formerly standard-version).
 *
 * Bump files : .semver, pyproject.toml, ralph/__init__.py
 * Changelog  : CHANGELOG.md  (via Handlebars templates in .changelog-templates/)
 * Repo       : https://github.com/joserprieto/ralph-orchestrator
 *
 * Usage:
 *   npx commit-and-tag-version                # auto-detect bump
 *   npx commit-and-tag-version --release-as minor
 *   npx commit-and-tag-version --dry-run
 */

const config = {
  // ── Tag & commit ────────────────────────────────────────────────────
  header: "# Changelog\n\nAll notable changes to **ralph-orchestrator** will be documented in this file.\n\nThe format is based on [Keep a Changelog](https://keepachangelog.com/), and this project adheres to [Semantic Versioning](https://semver.org/).\n",
  tagPrefix: "v",
  commitUrlFormat: "https://github.com/joserprieto/ralph-orchestrator/commit/{{hash}}",
  compareUrlFormat:
    "https://github.com/joserprieto/ralph-orchestrator/compare/{{previousTag}}...{{currentTag}}",
  issueUrlFormat: "https://github.com/joserprieto/ralph-orchestrator/issues/{{id}}",
  userUrlFormat: "https://github.com/{{user}}",
  releaseCommitMessageFormat: "chore(release): {{currentTag}}",

  // ── Handlebars templates ────────────────────────────────────────────
  writerOpts: {
    mainTemplate: ".changelog-templates/template.hbs",
    headerPartial: ".changelog-templates/header.hbs",
    commitPartial: ".changelog-templates/commit.hbs",
    footerPartial: ".changelog-templates/footer.hbs",
  },

  // ── Conventional-commit types shown in the CHANGELOG ────────────────
  types: [
    { type: "feat", section: "Features" },
    { type: "fix", section: "Bug Fixes" },
    { type: "perf", section: "Performance Improvements" },
    { type: "revert", section: "Reverts" },
    { type: "docs", section: "Documentation", hidden: false },
    { type: "style", section: "Styles", hidden: true },
    { type: "chore", section: "Miscellaneous Chores", hidden: true },
    { type: "refactor", section: "Code Refactoring", hidden: false },
    { type: "test", section: "Tests", hidden: true },
    { type: "build", section: "Build System", hidden: false },
    { type: "ci", section: "Continuous Integration", hidden: true },
  ],

  // ── Files that contain the version string to bump ───────────────────
  bumpFiles: [
    {
      filename: ".semver",
      type: "plain-text",
    },
    {
      filename: "pyproject.toml",
      updater: {
        readVersion(contents) {
          const match = contents.match(/^version\s*=\s*"([^"]+)"/m);
          if (!match) {
            throw new Error("Could not find version in pyproject.toml");
          }
          return match[1];
        },
        writeVersion(contents, version) {
          return contents.replace(
            /^(version\s*=\s*")([^"]+)(")/m,
            `$1${version}$3`,
          );
        },
      },
    },
    {
      filename: "ralph/__init__.py",
      updater: {
        readVersion(contents) {
          const match = contents.match(/__version__\s*=\s*"([^"]+)"/);
          if (!match) {
            throw new Error(
              "Could not find __version__ in ralph/__init__.py",
            );
          }
          return match[1];
        },
        writeVersion(contents, version) {
          return contents.replace(
            /(__version__\s*=\s*")([^"]+)(")/,
            `$1${version}$3`,
          );
        },
      },
    },
  ],
};

module.exports = config;
