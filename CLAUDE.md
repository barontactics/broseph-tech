# Claude Code Configuration

## Python Environment
Always use the virtual environment for Python commands:
- Activate venv before running any Python scripts: `source venv/bin/activate`
- Use `python` instead of `python3` when venv is active
- Install packages in venv: `pip install <package>`

## Virtual Environment Setup
**ALWAYS create and use venv for all Python operations.**

If venv doesn't exist, create it first:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Before any Python command, ensure venv exists and is activated.

## Command Execution
- **Never use timeout parameter** for Bash commands - let long-running processes complete
- For Whisper transcription, expect long run times (5-30+ minutes per video)
