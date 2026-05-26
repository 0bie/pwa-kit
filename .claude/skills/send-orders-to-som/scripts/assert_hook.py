import json
from pathlib import Path

# these two globals should be set by the skill step 2.4
CARTRIDGE_NAME = None
EXPECTED_HOOK_SCRIPT = None

def read_json(file_path: str) -> [str, str]:
    """
    load data from a JSON file into a python dictionary or list
    """
    try:
        with open(file_path) as file:
            data = json.load(file)
            # print(f'data: {data}')
            return data
    except FileNotFoundError:
        print(f'File {file_path} not found')
        raise
    except PermissionError:
        print(f'Cannot access {file_path}')
        raise
    except json.JSONDecodeError:
        print('Failed to decode JSON')
        raise

def assert_hook() -> bool:
    """
    check the skill output matches the expected hook configuration and script
    read the generated configuration file and compare the hook script
    `CARTRIDGE_NAME` is global of type str set in previous step
    `EXPECTED_HOOK_SCRIPT` is global of type str set in previous step
    """
    base_path = Path('./')
    config_path = base_path / CARTRIDGE_NAME / 'cartridges' / CARTRIDGE_NAME / 'hooks.json'
  
    get_script_path = read_json(config_path).get('hooks')[0]['script']
    script_path = base_path / CARTRIDGE_NAME / 'cartridges' / CARTRIDGE_NAME / get_script_path

    # check if hook script file exists
    assert script_path.exists(), f'Error: File does not exist at {script_path}'

    # store and sanitize hook file content
    actual_hook_script = script_path.read_text(encoding='utf-8')

    # remove markdown backticks
    sanitized_actual_hook_script = actual_hook_script.replace('`', '')
    sanitized_expected_hook_script = EXPECTED_HOOK_SCRIPT.replace('`', '')

    # collapse hidden characters - whitespace, tabs, \n, ...
    sanitized_actual_hook_script = ' '.join(sanitized_actual_hook_script.split())
    sanitized_expected_hook_script = ' '.join(sanitized_expected_hook_script.split())

    # compare hook file content
    if sanitized_actual_hook_script != sanitized_expected_hook_script:
        raise ValueError(f"Step 2 failed: hook script does not match.\nExpected: '{sanitized_expected_hook_script!r}'\nGot: '{sanitized_actual_hook_script!r}'")
    else:
        print('Step 2 passed: hook script matches')
        return True
    
assert_hook()
