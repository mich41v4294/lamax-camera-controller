import pytest
import requests
from unittest.mock import MagicMock, mock_open

from camera_api import CameraAPI
from errors import CameraConnectionError, InvalidResponseError, CommandNotSupportedError

@pytest.fixture
def mock_model():
    """Fixture for a mocked camera model."""
    model = MagicMock()
    model.get_model_name.return_value = "TestModel"
    model.cgi_base_path = "/test-cgi/"
    model.test_command.return_value = "test_endpoint"
    return model

@pytest.fixture
def camera_api(mock_model):
    """Fixture for a CameraAPI instance with a mocked model."""
    return CameraAPI(camera_ip="192.168.1.1", model=mock_model)

def test_initialization(camera_api, mock_model):
    """Test that the CameraAPI is initialized correctly."""
    assert camera_api.camera_ip == "192.168.1.1"
    assert camera_api.model == mock_model
    assert camera_api.cgi_base_url == "http://192.168.1.1/test-cgi/"
    assert camera_api.file_base_url == "http://192.168.1.1/"

def test_call_success(camera_api, mock_model, mocker):
    """Test a successful method call."""
    mock_send = mocker.patch.object(camera_api, '_send_command', return_value={"status": "ok"})

    response = camera_api.call("test_command", "arg1", kwarg1="kwarg_val")

    mock_model.test_command.assert_called_once_with("arg1", kwarg1="kwarg_val")
    mock_send.assert_called_once_with("test_endpoint")
    assert response == {"status": "ok"}

def test_call_command_not_supported(camera_api, mock_model):
    """Test calling a command that the model does not support."""
    # The hasattr check in camera_api.call should handle this.
    # We need to make sure the mock doesn't have the attribute.
    del mock_model.unsupported_command

    with pytest.raises(CommandNotSupportedError) as excinfo:
        camera_api.call("unsupported_command")
    assert "The command 'unsupported_command' is not supported by the 'TestModel' model." in str(excinfo.value)

def test_send_command_success(camera_api, mocker):
    """Test sending a command successfully."""
    mock_response = MagicMock()
    mock_response.text = 'var status="Success";'
    mock_requests_get = mocker.patch('requests.get', return_value=mock_response)
    mock_parse = mocker.patch.object(camera_api, '_parse_response', return_value={"status": "Success"})

    response = camera_api._send_command("my_endpoint")

    mock_requests_get.assert_called_once_with("http://192.168.1.1/test-cgi/my_endpoint", timeout=10)
    mock_response.raise_for_status.assert_called_once()
    mock_parse.assert_called_once_with('var status="Success";')
    assert response == {"status": "Success"}

def test_send_command_connection_error(camera_api, mocker):
    """Test a connection error when sending a command."""
    mocker.patch('requests.get', side_effect=requests.exceptions.RequestException("Test Error"))

    with pytest.raises(CameraConnectionError) as excinfo:
        camera_api._send_command("my_endpoint")
    assert "Error communicating with camera: Test Error" in str(excinfo.value)

def test_send_command_no_endpoint(camera_api):
    """Test calling _send_command with no endpoint."""
    with pytest.raises(ValueError, match="No endpoint provided."):
        camera_api._send_command(None)

# --- Tests for _parse_response ---

@pytest.mark.parametrize("response_text, expected_dict", [
    ("", {}),
    ('var key="value";', {"key": "value"}),
    ('var key="value";\r\nvar key2="value2";', {"key": "value", "key2": "value2"}),
    ('var key="value";var key2="value2"', {"key": "value", "key2": "value2"}),
    ('var key="value"', {"key": "value"}),
    ('Success', {"status": "Success"}),
    ('[{"id":1,"name":"file"}]', {"data": [{"id": 1, "name": "file"}]}),
    ('   \r\n  [{"id":1}] \r\n  ', {"data": [{"id": 1}]}),
    ("var a=\"1\";var b=\"2\";var c=\"3\";", {"a": "1", "b": "2", "c": "3"}),
    ("var a=\"1\"; var b=2; var c=3;", {"a": "1", "b": "2", "c": "3"}), # no quotes
])
def test_parse_response_valid(camera_api, response_text, expected_dict):
    """Test parsing various valid response formats."""
    assert camera_api._parse_response(response_text) == expected_dict

def test_parse_response_invalid_json(camera_api):
    """Test parsing a malformed JSON response."""
    with pytest.raises(InvalidResponseError, match="Could not decode JSON from response."):
        camera_api._parse_response('[{"id":1,}]')

# --- Tests for download_file ---

def test_download_file_success(camera_api, mocker):
    """Test downloading a file successfully."""
    mock_response = MagicMock()
    mock_response.iter_content.return_value = [b"chunk1", b"chunk2"]
    mock_requests_get = mocker.patch('requests.get', return_value=mock_response)
    m = mock_open()
    mocker.patch('builtins.open', m)

    result = camera_api.download_file("remote/path.jpg", "local/path.jpg")

    mock_requests_get.assert_called_once_with("http://192.168.1.1/remote/path.jpg", timeout=60, stream=True)
    m.assert_called_once_with("local/path.jpg", "wb")
    handle = m()
    handle.write.assert_any_call(b"chunk1")
    handle.write.assert_any_call(b"chunk2")
    assert result is True

def test_download_file_connection_error(camera_api, mocker):
    """Test a connection error during file download."""
    mocker.patch('requests.get', side_effect=requests.exceptions.RequestException("Download Error"))

    with pytest.raises(CameraConnectionError) as excinfo:
        camera_api.download_file("remote/path.jpg", "local/path.jpg")
    assert "Error downloading file: Download Error" in str(excinfo.value)
