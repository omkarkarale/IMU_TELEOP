import unittest
from imu_teleop.control.teleop_state_machine import TeleopState, TeleopStateMachine


class TestStateMachine(unittest.TestCase):
    def test_state_machine_happy_path(self):
        sm = TeleopStateMachine()
        self.assertEqual(sm.state, TeleopState.DISCONNECTED)

        self.assertTrue(sm.on_connect())
        self.assertEqual(sm.state, TeleopState.CONNECTED)

        self.assertTrue(sm.on_calibration_start())
        self.assertEqual(sm.state, TeleopState.CALIBRATING)

        self.assertTrue(sm.on_calibration_complete())
        self.assertEqual(sm.state, TeleopState.READY)

        self.assertTrue(sm.on_enable())
        self.assertEqual(sm.state, TeleopState.ENABLED)

        sm.on_disable()
        self.assertEqual(sm.state, TeleopState.READY)

    def test_state_machine_fault_latching(self):
        sm = TeleopStateMachine()
        sm.on_connect()
        sm.on_calibration_complete()
        sm.on_enable()

        sm.trigger_fault("EMERGENCY_STOP")
        self.assertEqual(sm.state, TeleopState.FAULT)

        self.assertFalse(sm.on_enable())

        self.assertTrue(sm.acknowledge_fault())
        self.assertEqual(sm.state, TeleopState.RECOVERY_REQUIRED)

        self.assertTrue(sm.clear_recovery())
        self.assertEqual(sm.state, TeleopState.CONNECTED)


if __name__ == "__main__":
    unittest.main()
