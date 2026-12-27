/* -*- mode: C -*-  */
/*
   IGraph library.
   Copyright (C) 2010-2023  Tamas Nepusz <ntamas@gmail.com>

   This program is free software; you can redistribute it and/or modify
   it under the terms of the GNU General Public License as published by
   the Free Software Foundation; either version 2 of the License, or
   (at your option) any later version.

   This program is distributed in the hope that it will be useful,
   but WITHOUT ANY WARRANTY; without even the implied warranty of
   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
   GNU General Public License for more details.

   You should have received a copy of the GNU General Public License
   along with this program; if not, write to the Free Software
   Foundation, Inc.,  51 Franklin Street, Fifth Floor, Boston, MA
   02110-1301 USA

*/

#include "filehandle.h"
#include "pyhelpers.h"

#ifdef _WIN32
#include <io.h>
#else
#include <unistd.h>
#endif

/**
 * Duplicates a file descriptor using Python's os.dup(). Unlike dup() in C, this
 * makes sure that the new descriptor is not inherited by child processes.
 *
 * \return the new file descriptor, or -1 if an error happened. An appropriate
 *   Python exception is raised in this case.
 */
static int igraphmodule_i_dup(int fd) {
    PyObject *os_module, *result;
    int new_fd;

    os_module = PyImport_ImportModule("os");
    if (os_module == NULL) {
        return -1;
    }

    result = PyObject_CallMethod(os_module, "dup", "i", fd);
    Py_DECREF(os_module);
    if (result == NULL) {
        return -1;
    }

    /* Python integers are accepted as file descriptors as they are */
    new_fd = PyObject_AsFileDescriptor(result);
    Py_DECREF(result);

    return new_fd;
}

/**
 * \ingroup python_interface_filehandle
 * \brief Constructs a new file handle object from a Python object.
 *
 * \return 0 if everything was OK, 1 otherwise. An appropriate Python
 *   exception is raised in this case.
 */
int igraphmodule_filehandle_init(igraphmodule_filehandle_t* handle,
        PyObject* object, char* mode) {
    int fd;

    if (object == NULL || PyLong_Check(object)) {
        PyErr_SetString(PyExc_TypeError, "String or file-like object expected.");
        return 1;
    }

    handle->fp = NULL;
    handle->need_close = 0;
    handle->object = NULL;

    if (PyBaseString_Check(object)) {
        /* We have received a string; we need to open the file denoted by this
         * string now and mark that we opened the file ourselves (so we need
         * to close it when igraphmodule_filehandle_destroy is invoked). */
        handle->object = igraphmodule_PyFile_FromObject(object, mode);
        if (handle->object == NULL) {
            /* Could not open the file; just return an error code because an
             * exception was raised already */
            return 1;
        }
        /* Remember that we need to close the file ourselves */
        handle->need_close = 1;
    } else {
        /* This is probably a file-like object; store a reference for it and
         * we will handle it later */
        handle->object = object;
        Py_INCREF(handle->object);

        /* Data that Python has buffered must reach the file before anything
         * that we write. Objects that have only a fileno() method are allowed.
         * Do not flush when reading, as read-only objects may not support it. */
        if (mode[0] != 'r' && PyObject_HasAttrString(object, "flush")) {
            PyObject* result = PyObject_CallMethod(object, "flush", NULL);
            if (result == NULL) {
                igraphmodule_filehandle_destroy(handle);
                return 1;
            }
            Py_DECREF(result);
        }
    }

    /* At this stage, handle->object is something we can handle.
     * We have to call PyObject_AsFileDescriptor instead
     * and then fdopen() it to get the corresponding FILE* object.
     * The descriptor belongs to the Python object, but fclose() also closes
     * the descriptor of the stream, so the stream needs its own copy.
     */
    fd = PyObject_AsFileDescriptor(handle->object);
    if (fd != -1) {
        fd = igraphmodule_i_dup(fd);
    }
    if (fd == -1) {
        igraphmodule_filehandle_destroy(handle);
        /* This already called Py_DECREF(handle->object), no need to call it */
        return 1;
    }

    handle->fp = fdopen(fd, mode);
    if (handle->fp == NULL) {
        close(fd);
        igraphmodule_filehandle_destroy(handle);
        /* This already called Py_DECREF(handle->object), no need to call it */
        PyErr_SetString(PyExc_RuntimeError, "fdopen() failed unexpectedly.");
        return 1;
    }

    return 0;
}

/**
 * \ingroup python_interface_filehandle
 * \brief Destroys the file handle object.
 */
void igraphmodule_filehandle_destroy(igraphmodule_filehandle_t* handle) {
    PyObject *exc_type = NULL, *exc_value = NULL, *exc_traceback = NULL;

    if (handle->fp != NULL) {
        /* When reading stops before the end of a seekable file, fflush() moves
         * the file position, shared with the Python object, back to the end of
         * the data consumed. fclose() alone does not do this on all platforms.
         * fclose() closes only our own copy of the file descriptor. */
        fflush(handle->fp);
        fclose(handle->fp);
        handle->fp = NULL;
    }

    if (handle->object != NULL) {
        /* igraphmodule_PyFile_Close might mess up the stored exception, so let's
         * store the current exception state and restore it */
        PyErr_Fetch(&exc_type, &exc_value, &exc_traceback);
        if (handle->need_close) {
            if (igraphmodule_PyFile_Close(handle->object)) {
                PyErr_WriteUnraisable(Py_None);
            }
        }
        Py_DECREF(handle->object);
        PyErr_Restore(exc_type, exc_value, exc_traceback);
        exc_type = exc_value = exc_traceback = NULL;
        handle->object = NULL;
    }

    handle->need_close = 0;
}

/**
 * \ingroup python_interface_filehandle
 * \brief Returns the file encapsulated by the given \c igraphmodule_filehandle_t.
 */
FILE* igraphmodule_filehandle_get(const igraphmodule_filehandle_t* handle) {
    return handle->fp;
}
