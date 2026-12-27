from app.schemas.task import TaskCreate, TaskRead, TaskUpdate


class InMemoryStorage:
    """Хранилище задач в памяти приложения."""

    def __init__(self) -> None:
        self.tasks: dict[int, TaskRead] = {}
        self.next_id = 1


class TaskService:
    """Обработка задач: список, чтение, создание, обновление, удаление."""

    def __init__(self, storage: InMemoryStorage) -> None:
        self._storage = storage

    def list_tasks(self) -> list[TaskRead]:
        return list(self._storage.tasks.values())

    def get_task(self, task_id: int) -> TaskRead | None:
        return self._storage.tasks.get(task_id)

    def create_task(self, data: TaskCreate) -> TaskRead:
        task = TaskRead(id=self._storage.next_id, title=data.title, description=data.description)
        self._storage.tasks[task.id] = task
        self._storage.next_id += 1
        return task

    def update_task(self, task_id: int, data: TaskUpdate) -> TaskRead | None:
        task = self._storage.tasks.get(task_id)
        if task is None:
            return None
        updated = task.model_copy(update=data.model_dump(exclude_unset=True))
        self._storage.tasks[task_id] = updated
        return updated

    def delete_task(self, task_id: int) -> bool:
        return self._storage.tasks.pop(task_id, None) is not None


STORAGE = InMemoryStorage()


def get_task_service() -> TaskService:
    """Зависимость FastAPI: возвращает сервис поверх общего хранилища.

    Хранилище существует в единственном экземпляре на всё приложение,
    поэтому данные не теряются между запросами.
    """
    return TaskService(STORAGE)
