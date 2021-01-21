import time

from fluent import event
from fluent import sender

timestamp_format = '%Y-%m-%dT%H:%M:%S%Z'


def _create_logger_connection(tag, host='localhost', port=24223):
    sender.setup(tag, host=host, port=port)


def _close_logger_connection():
    sender.close()


def _logger(action, status, message, error):
    event.Event('log.' + status, {
        'action': action,
        'type': status,
        'message': message,
        'error': error,
        'timestamp': time.strftime(timestamp_format)
    })


def log_to_fluentd(tag, action, status, message=None, error=None):
    _create_logger_connection(tag)
    try:
        if message and error:
            raise ValueError('Both success and error messages are defined simultaneously!')
        elif status.lower() in ['success', 'error']:
            _logger(action, status, message, error)
        else:
            raise ValueError(status)
    except ValueError as incorrect_value:
        _logger('Error logging', 'error', None, 'Incorrect value - {}'.format(incorrect_value))
    finally:
        _close_logger_connection()
