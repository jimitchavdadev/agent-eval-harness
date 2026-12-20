from eval_harness.models import TaskSpec
from eval_harness.tasks.concurrency_edge import CONCURRENCY_EDGE_TASKS
from eval_harness.tasks.data_ops import DATA_OPS_TASKS
from eval_harness.tasks.python_bugs import PYTHON_BUG_TASKS
from eval_harness.tasks.security_cli import SECURITY_CLI_TASKS


def load_all_tasks() -> list[TaskSpec]:
    return [
        *PYTHON_BUG_TASKS,
        *DATA_OPS_TASKS,
        *SECURITY_CLI_TASKS,
        *CONCURRENCY_EDGE_TASKS,
    ]


def task_by_id(task_id: str) -> TaskSpec:
    for t in load_all_tasks():
        if t.task_id == task_id:
            return t
    raise KeyError(f"Unknown task_id: {task_id}")
