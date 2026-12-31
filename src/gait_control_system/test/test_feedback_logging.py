"""Exercise feedback log severity transitions without ROS or CAN hardware."""
import ast
import inspect
from pathlib import Path
from types import SimpleNamespace
import unittest


class CallSiteLogger:
    def __init__(self):
        self.sites = {}
        self.messages = []

    def _log(self, severity, message):
        caller = inspect.currentframe().f_back.f_back
        site = (caller.f_code, caller.f_lineno)
        previous = self.sites.setdefault(site, severity)
        if previous != severity:
            raise ValueError('Logger severity cannot be changed between calls.')
        self.messages.append((severity, message))

    def warn(self, message):
        self._log('warn', message)

    def info(self, message):
        self._log('info', message)


class FeedbackLoggingTest(unittest.TestCase):
    def test_severity_can_change_between_feedback_reports(self):
        source = Path(__file__).resolve().parents[1] / 'gait_control_system' / 'motor_controller.py'
        tree = ast.parse(source.read_text(encoding='utf-8'))
        method = next(node for node in ast.walk(tree)
                      if isinstance(node, ast.FunctionDef) and node.name == 'monitor_feedback')
        namespace = {'LEFT_MOTOR_ID': 1, 'RIGHT_MOTOR_ID': 2}
        exec(compile(ast.Module(body=[method], type_ignores=[]), str(source), 'exec'), namespace)
        logger = CallSiteLogger()
        state = dict(command_torque_nm=None, fresh=False, age_ms=None)
        controller = SimpleNamespace(
            poll_feedback=lambda **kwargs: 0,
            active_report_target_hz=50,
            feedback_monitor_last_log_time=0,
            feedback_log_handle=None,
            get_motor_feedback_status=lambda *args, **kwargs: state,
            get_logger=lambda: logger,
        )
        for now, expected in enumerate((False, True, False, True), start=1):
            self.assertEqual(namespace['monitor_feedback'](controller, now=now, expected=expected), 0)
        self.assertEqual([level for level, _ in logger.messages], ['info', 'warn', 'info', 'warn'])
        self.assertTrue(all('RS02' in message for _, message in logger.messages))


if __name__ == '__main__':
    unittest.main()
