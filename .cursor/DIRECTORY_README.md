# Cursor Agent Context Files

## Purpose

This directory contains context files and documentation for AI agents (like Cursor) working on the LocalStack codebase. These files provide rich context, investigation guides, and process documentation to help AI assistants understand the project structure and contribute effectively.

## Directory Structure

- **README.md** - Project-specific setup and workflow instructions for LocalStack
- **LOCALSTACK_AGENT_CONTEXT.md** - Comprehensive AI agent context including mission, codebase architecture, and investigation strategies
- **LOCALSTACK_INVESTIGATION_METADATA.md** - Detailed technical checklists and investigation roadmap
- **LOCALSTACK_GITHUB_ISSUE.md** - Draft GitHub issue for Step Functions CloudFormation v2 investigation
- **GITHUB_ISSUE_SUBMISSION_GUIDE.md** - Process documentation for submitting issues to LocalStack

## Usage

### For AI Assistants

These files are designed to be read by AI agents to provide:

- Project context and architecture understanding
- Investigation strategies and methodologies
- Technical checklists and validation criteria
- Process guidelines and best practices

### For Human Developers

While primarily designed for AI agents, these files also serve as:

- Comprehensive investigation documentation
- Reference guides for complex debugging
- Checklists for systematic problem-solving
- Templates for issue submission and documentation

## Maintenance

- **Keep Current**: Update files as investigation progresses
- **Track Progress**: Check off items in checklists as completed
- **Add Findings**: Document new discoveries in appropriate files
- **Version Control**: All files in this directory are tracked in git for team collaboration

## File Naming Conventions

- Use `UPPER_CASE_WITH_UNDERSCORES.md` for metadata and context files
- Prefix with project/topic name (e.g., `LOCALSTACK_*`, `GITHUB_*`)
- Use descriptive names that clearly indicate file purpose
- Keep `README.md` for human-facing quick start information

## Temporary Files

The following patterns are excluded from git tracking (see `.gitignore`):

- `scratch/` - Temporary working directory
- `temp_*` - Temporary files
- `personal_notes.md` - Personal investigation notes
- `*.tmp`, `*.draft` - Draft and temporary files

## Contributing

When adding new context files:

1. Follow the established naming conventions
2. Use markdown format with clear structure
3. Include actionable checklists where appropriate
4. Provide code examples and references
5. Keep content focused and well-organized

---

**Note**: This directory structure is designed to support AI-assisted development workflows while remaining useful for traditional development practices.
