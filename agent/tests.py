from django.test import TestCase
from unittest.mock import MagicMock, patch
from .loop import AgentLoop
from .executor import Executor
import tempfile
import shutil
import os

class AgentLoopTests(TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    @patch('agent.loop.time.sleep') # Mock sleep to speed up test
    @patch('agent.loop.Executor')
    def test_initialize_project_fails_if_container_exits(self, MockExecutor, mock_sleep):
        # Setup mock executor instance
        mock_executor_instance = MockExecutor.return_value
        mock_executor_instance.container_name = "test-agent"
        mock_executor_instance.is_container_running.return_value = False
        
        # Initialize loop with real temp dir
        agent = AgentLoop("test-run", self.test_dir, port=3000)
        # Manually attach the mocked executor because AgentLoop instantiates it internally
        # Actually, since we mocked the class Executor, AgentLoop gets a mock instance.
        # We need to make sure the instance AgentLoop got has the behavior we want.
        # The mock_executor_instance above IS what AgentLoop.executor becomes (because return_value).
        
        # Test initialization failure
        with self.assertRaises(RuntimeError) as cm:
            agent.initialize_project()
        
        self.assertIn("Project build/initialization failed", str(cm.exception))

    @patch('agent.loop.time.sleep')
    @patch('agent.loop.Executor')
    def test_initialize_project_succeeds_if_container_running(self, MockExecutor, mock_sleep):
        # Setup mock executor instance
        mock_executor_instance = MockExecutor.return_value
        mock_executor_instance.container_name = "test-agent"
        mock_executor_instance.is_container_running.return_value = True
        
        # Initialize loop with real temp dir
        agent = AgentLoop("test-run", self.test_dir, port=3000)
        
        # Test initialization success
        try:
            agent.initialize_project()
        except RuntimeError:
            self.fail("initialize_project raised RuntimeError unexpectedly!")
