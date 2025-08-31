import pytest
import os
import sys
from main import discover_models
from models.base import CameraModel

def test_discover_models_with_temp_dir(tmp_path):
    """
    Test the refactored discover_models function using a real temporary
    directory structure.
    """
    models_dir = tmp_path / "my_test_models"
    models_dir.mkdir()
    (models_dir / "__init__.py").touch()

    # Write the concrete model to a file in the temp directory
    (models_dir / "valid_model.py").write_text(
        "from models.base import CameraModel\n"
        "class ValidModel(CameraModel):\n"
        "    def __init__(self):\n"
        "        super().__init__('Valid Model', '/cgi-bin/valid/')\n"
        "    def get_model_name(self): return 'Valid Model'\n"
        "    def get_cli_name(self): return 'valid'\n"
        "    def get_actions(self): pass\n"
        "    def get_parameter_options(self, w, n): pass\n"
        "    def set_parameter(self, w, n, v): pass\n"
        "    def get_sd_card_status(self): pass\n"
        "    def format_sd_card(self): pass\n"
        "    def start_recording(self): pass\n"
        "    def stop_recording(self): pass\n"
        "    def take_picture(self): pass\n"
        "    def get_all_workmodes(self): pass\n"
        "    def set_workmode(self, w): pass\n"
        "    def get_current_workmode(self): pass\n"
        "    def get_current_status(self): pass\n"
        "    def get_device_info(self): pass\n"
        "    def set_system_time(self, t): pass\n"
        "    def get_wifi_info(self): pass\n"
        "    def set_wifi_settings(self, s, p): pass\n"
        "    def get_battery_status(self): pass\n"
        "    def get_file_count(self): pass\n"
        "    def get_file_list(self, s, e): pass\n"
        "    def delete_file(self, p): pass\n"
        "    def get_file_info(self, p): pass\n"
        "    def get_parameter(self, w, n): pass\n"
        "    def get_led_state(self): pass\n"
        "    def set_led_state(self, e): pass\n"
        "    def get_device_capabilities(self): pass\n"
        "    def get_viewfield(self): pass\n"
        "    def set_viewfield(self, f): pass\n"
        "    def get_flip(self): pass\n"
        "    def set_flip(self, e): pass\n"
        "    def get_time_osd(self): pass\n"
        "    def set_time_osd(self, e): pass\n"
        "    def get_screen_auto_sleep(self): pass\n"
        "    def set_screen_auto_sleep(self, t): pass\n"
        "    def get_boot_action(self): pass\n"
        "    def set_boot_action(self, a): pass\n"
        "    def get_audio_encode(self): pass\n"
        "    def set_audio_encode(self, e): pass\n"
        "    def get_screen_brightness(self): pass\n"
        "    def reset(self): pass\n"
        "    def get_stresstest_scenario(self): pass\n"
    )

    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

    discovered = discover_models(path=str(models_dir))

    assert 'valid' in discovered
    assert len(discovered) == 1

    if project_root in sys.path:
        sys.path.remove(project_root)
