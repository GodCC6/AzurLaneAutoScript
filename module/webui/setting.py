import multiprocessing
import os
import sys
import tempfile
import threading
from multiprocessing.managers import SyncManager
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Generic, TypeVar

if TYPE_CHECKING:
    from module.config.config_updater import ConfigUpdater
    from module.webui.config import DeployConfig

T = TypeVar("T")


class cached_class_property(Generic[T]):
    """
    Code from https://github.com/dssg/dickens
    Add typing support

    Descriptor decorator implementing a class-level, read-only
    property, which caches its results on the class(es) on which it
    operates.
    Inheritance is supported, insofar as the descriptor is never hidden
    by its cache; rather, it stores values under its access name with
    added underscores. For example, when wrapping getters named
    "choices", "choices_" or "_choices", each class's result is stored
    on the class at "_choices_"; decoration of a getter named
    "_choices_" would raise an exception.
    """

    class AliasConflict(ValueError):
        pass

    def __init__(self, func: Callable[..., T]):
        self.__func__ = func
        self.__cache_name__ = '_{}_'.format(func.__name__.strip('_'))
        if self.__cache_name__ == func.__name__:
            raise self.AliasConflict(self.__cache_name__)

    def __get__(self, instance, cls=None) -> T:
        if cls is None:
            cls = type(instance)

        try:
            return vars(cls)[self.__cache_name__]
        except KeyError:
            result = self.__func__(cls)
            setattr(cls, self.__cache_name__, result)
            return result


def manager_temp_dir():
    """
    Stable directory for the multiprocessing Manager listener and its pymp-* temp dir.

    macOS periodically removes entries from the per-user ``/var/folders/.../T`` temp
    directory. If the long-lived WebUI Manager listener disappears, starting a new
    instance fails with FileNotFoundError until the whole GUI service restarts.
    Keep the Manager temp area in the user cache directory instead, and fall back to
    the platform temp dir if it cannot be created.

    Returns:
        str | None
    """
    if sys.platform == 'darwin':
        path = Path.home() / 'Library' / 'Caches' / 'AzurLaneAutoScript' / 'tmp'
    elif os.name == 'nt':
        base = os.environ.get('LOCALAPPDATA') or str(Path.home() / 'AppData' / 'Local')
        path = Path(base) / 'AzurLaneAutoScript' / 'tmp'
    else:
        base = os.environ.get('XDG_CACHE_HOME') or str(Path.home() / '.cache')
        path = Path(base) / 'AzurLaneAutoScript' / 'tmp'
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError:
        return None
    return str(path)


class State:
    """
    Shared settings
    """

    _init = False
    _clearup = False

    restart_event: threading.Event = None
    manager: SyncManager = None
    electron: bool = False
    theme: str = "default"

    @classmethod
    def init(cls):
        temp_dir = manager_temp_dir()
        old_tempdir = tempfile.tempdir
        env_names = ('TEMP', 'TMP') if os.name == 'nt' else ('TMPDIR',)
        old_env = {name: os.environ.get(name) for name in env_names}
        try:
            if temp_dir:
                tempfile.tempdir = temp_dir
                for name in env_names:
                    os.environ[name] = temp_dir
            # Manager's server process is spawned on macOS/Windows, so it only inherits
            # the temp directory through the environment, not tempfile.tempdir.
            cls.manager = multiprocessing.Manager()
        finally:
            tempfile.tempdir = old_tempdir
            for name, value in old_env.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value
        cls._init = True

    @classmethod
    def clearup(cls):
        cls.manager.shutdown()
        cls._clearup = True

    @cached_class_property
    def deploy_config(self) -> "DeployConfig":
        """
        Returns:
            DeployConfig：
        """
        from module.webui.config import DeployConfig

        return DeployConfig()

    @cached_class_property
    def config_updater(self) -> "ConfigUpdater":
        """
        Returns:
            ConfigUpdater：
        """
        from module.config.config_updater import ConfigUpdater

        return ConfigUpdater()
