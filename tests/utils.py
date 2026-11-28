"""Utility functions for unit testing."""

import os
import platform
import tempfile

from contextlib import contextmanager
from textwrap import dedent

__all__ = ("temporary_file",)


@contextmanager
def overridden_configuration(key, value):
    from igraph import config

    old_value = config[key]
    config[key] = value
    try:
        yield
    finally:
        config[key] = old_value


@contextmanager
def temporary_file(content=None, mode=None, binary=False):
    tmpf, tmpfname = tempfile.mkstemp()
    os.close(tmpf)

    if mode is None:
        if content is None:
            mode = "rb"
        else:
            mode = "wb"

    tmpf = open(tmpfname, mode)
    if content is not None:
        if hasattr(content, "encode") and not binary:
            tmpf.write(dedent(content).encode("utf8"))
        else:
            tmpf.write(content)

    tmpf.close()
    yield tmpfname
    try:
        os.unlink(tmpfname)
    except Exception:
        # ignore exceptions; it happens sometimes on Windows in the CI environment
        # that it cannot remove the temporary file because another process (?) is
        # using it...
        pass


is_pypy = platform.python_implementation() == "PyPy"


class BadBool:
    """Object whose conversion to a boolean raises an exception.

    Used to test that errors raised while converting a Python object to a
    boolean are propagated correctly from the C extension.
    """

    def __bool__(self):
        raise ValueError("Cannot convert to boolean.")
