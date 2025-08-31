import pytest
from models.lamax_x10_1 import LamaxX10_1
from models.lamax_x9_1 import LamaxX9_1
from urllib.parse import quote

# --- Tests for LamaxX10_1 ---

@pytest.fixture
def x10_model():
    """Fixture for the LamaxX10_1 model."""
    return LamaxX10_1()

def test_lamax_x10_1_init(x10_model):
    """Test the initialization of the LamaxX10_1 model."""
    assert x10_model.model_name == "LAMAX X10.1"
    assert x10_model.cgi_base_path == "/cgi-bin/hi3510/"
    assert x10_model.workmode_map['video'] == '20'
    assert x10_model.setting_map['Resolution'] == '0'

@pytest.mark.parametrize("method_name, args, expected", [
    ("get_parameter", ("video", "Resolution"), "getparameter.cgi?&-workmode=video&-type=0"),
    ("set_parameter", ("photo", "Resolution", "12M"), "setparameter.cgi?&-workmode=photo&-type=0&-value=12M"),
    ("get_sd_card_status", (), "getsdstate.cgi"),
    ("format_sd_card", (), "sdcommand.cgi?-format&-partition=1"),
    ("get_file_list", (1, 100), "getfilelistinfoios.cgi?&-start=1&-end=100"),
    ("set_flip", ("1",), "setflip.cgi?&-enable=1"),
    ("set_screen_auto_sleep", ("5",), "setscreenautosleep.cgi?&-time=5MIN"),
    ("set_screen_auto_sleep", ("OFF",), "setscreenautosleep.cgi?&-time=OFF"),
])
def test_lamax_x10_1_command_generation(x10_model, method_name, args, expected):
    """Test various command generation methods for LamaxX10_1."""
    method = getattr(x10_model, method_name)
    assert method(*args) == expected

def test_lamax_x10_1_set_system_time(x10_model):
    """Test the set_system_time command specifically."""
    assert x10_model.set_system_time("20230101120000") == "setsystime.cgi?-time=20230101120000"

def test_lamax_x10_1_not_implemented(x10_model):
    """Test that calling a not-implemented method raises an error."""
    with pytest.raises(NotImplementedError):
        x10_model.start_recording()
    with pytest.raises(NotImplementedError):
        x10_model.delete_file("some/path")

# --- Tests for LamaxX9_1 ---

@pytest.fixture
def x9_model():
    """Fixture for the LamaxX9_1 model."""
    return LamaxX9_1()

def test_lamax_x9_1_init(x9_model):
    """Test the initialization of the LamaxX9_1 model."""
    assert x9_model.model_name == "LAMAX X9.1"
    assert x9_model.cgi_base_path == "/cgi-bin/hi3510/"
    assert x9_model.workmode_map['NormalVideo'] == 'NormalVideo'
    assert x9_model.setting_map['Lens angle'] == 'Lens angle'

@pytest.mark.parametrize("method_name, args, expected", [
    ("get_parameter_options", ("NormalVideo", "Lens angle"), f"getsecondmenuitem.cgi?-workmode=NormalVideo&-name={quote('Lens angle')}"),
    ("set_parameter", ("NormalPhoto", "Resolution", "12M"), f"setcurparameter.cgi?-workmode=NormalPhoto&-name=Resolution&-value=12M"),
    ("start_recording", (), "record.cgi?&-cmd=start"),
    ("stop_recording", (), "record.cgi?&-cmd=stop"),
    ("take_picture", (), "photo.cgi?&-type=photo"),
    ("set_workmode", ("NormalVideo",), "setcurworkmode.cgi?-workmode=NormalVideo"),
    ("delete_file", ("/path/to/file.mov",), "deletefile.cgi?&-name=/path/to/file.mov"),
])
def test_lamax_x9_1_command_generation(x9_model, method_name, args, expected):
    """Test various command generation methods for LamaxX9_1."""
    method = getattr(x9_model, method_name)
    assert method(*args) == expected

def test_lamax_x9_1_not_implemented(x9_model):
    """Test that calling a method not available on X9.1 raises an error."""
    with pytest.raises(NotImplementedError):
        x9_model.get_led_state()
    with pytest.raises(NotImplementedError):
        x9_model.reset()
