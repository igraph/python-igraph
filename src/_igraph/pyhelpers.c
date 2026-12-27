/* vim:set ts=4 sw=2 sts=2 et:  */
/*
   IGraph library - Python interface.
   Copyright (C) 2006-2011  Tamas Nepusz <ntamas@gmail.com>
   5 Avenue Road, Staines, Middlesex, TW18 3AW, United Kingdom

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

#include "pyhelpers.h"

#include <stdbool.h>

#ifdef PY_IGRAPH_PROVIDES_PY_NONE
PyObject* Py_None;
#endif

#ifdef PY_IGRAPH_PROVIDES_BOOL_CONSTANTS
PyObject* Py_True;
PyObject* Py_False;
#endif

/**
 * Closes a Python file-like object by calling its close() method.
 */
int igraphmodule_PyFile_Close(PyObject* fileObj) {
  PyObject *result;

  result = PyObject_CallMethod(fileObj, "close", 0);
  if (result) {
    Py_DECREF(result);
    return 0;
  } else {
    /* Exception raised already */
    return 1;
  }
}

/**
 * Creates a Python file-like object from a Python object storing a string and
 * an ordinary C string storing the mode to open the file in.
 */
PyObject* igraphmodule_PyFile_FromObject(PyObject* filename, const char* mode) {
  PyObject *ioModule, *fileObj;

  ioModule = PyImport_ImportModule("io");
  if (ioModule == 0)
    return 0;

  fileObj = PyObject_CallMethod(ioModule, "open", "Os", filename, mode);
  Py_DECREF(ioModule);

  return fileObj;
}

/**
 * Creates a Python list and fills it with a pre-defined item.
 *
 * \param  len   the length of the list to be created
 * \param  item  the item with which the list will be filled
 */
PyObject* igraphmodule_PyList_NewFill(Py_ssize_t len, PyObject* item) {
	Py_ssize_t i;
	PyObject* result = PyList_New(len);

	if (result == 0) {
		return 0;
  }

	for (i = 0; i < len; i++) {
		Py_INCREF(item);
		if (PyList_SetItem(result, i, item)) {
          Py_DECREF(result);
          return 0;
        }
	}

	return result;
}

/**
 * Creates a Python list and fills it with zeroes.
 *
 * \param  len   the length of the list to be created
 */
PyObject* igraphmodule_PyList_Zeroes(Py_ssize_t len) {
	PyObject* zero = PyLong_FromLong(0);
	PyObject* result;

	if (zero == 0)
		return 0;

	result = igraphmodule_PyList_NewFill(len, zero);
	Py_DECREF(zero);
	return result;
}

/**
 * Converts a Python object to its string representation and returns it as
 * a C string.
 *
 * It is the responsibility of the caller to release the C string.
 */
char* igraphmodule_PyObject_ConvertToCString(PyObject* string) {
  char* result = NULL;

  if (string == NULL) {
    /* Nothing to do */
  } else if (PyBaseString_Check(string)) {
    result = igraphmodule_PyUnicode_CopyAsString(string);
  } else {
    string = PyObject_Str(string);
    if (string == NULL) {
      return NULL;
    }

    result = igraphmodule_PyUnicode_CopyAsString(string);
    Py_DECREF(string);
  }

  return result;
}

/**
 * Creates a Python range object with the given start and stop indices and step
 * size.
 *
 * The function returns a new reference. It is the responsibility of the caller
 * to release it. Returns \c NULL in case of an error.
 */
PyObject* igraphmodule_PyRange_create(Py_ssize_t start, Py_ssize_t stop, Py_ssize_t step) {
  static PyObject* builtin_module = 0;
  static PyObject* range_func = 0;
  PyObject* result;

  if (builtin_module == 0) {
    builtin_module = PyImport_ImportModule("builtins");
    if (builtin_module == 0) {
      return 0;
    }
  }

  if (range_func == 0) {
    range_func = PyObject_GetAttrString(builtin_module, "range");
    if (range_func == 0) {
      return 0;
    }
  }

  result = PyObject_CallFunction(range_func, "lll", start, stop, step);
  return result;
}

char* igraphmodule_PyUnicode_CopyAsString(PyObject* string) {
  PyObject* bytes;
  char* result;

  if (PyBytes_Check(string)) {
    bytes = string;
    Py_INCREF(bytes);
  } else {
    bytes = PyUnicode_AsUTF8String(string);
  }

  if (bytes == NULL) {
    return NULL;
  }

  result = PyBytes_AsString(bytes);
  if (result == NULL) {
    Py_DECREF(bytes);
    return NULL;
  }

  result = strdup(result);
  Py_DECREF(bytes);
  if (result == NULL) {
    PyErr_NoMemory();
  }

  return result;
}

/**
 * Checks whether a Python string is equal to a UTF-8 encoded C string.
 *
 * Returns 1 if they are equal, 0 if they are not (or if the Python object is
 * not a string), and -1 with a Python exception set if the C string could not
 * be converted to a Python string.
 *
 * Do not use the result directly as a boolean, as in
 * if (igraphmodule_PyUnicode_IsEqualToUTF8String(...)) { ... }; the error
 * value -1 would then count as a match. Check for a negative result first.
 */
int igraphmodule_PyUnicode_IsEqualToUTF8String(PyObject* py_string,
		const char* c_string) {
	PyObject* c_string_conv;
	int result;

	if (!PyUnicode_Check(py_string))
		return 0;

	c_string_conv = PyUnicode_FromString(c_string);
	if (c_string_conv == 0)
		return -1;

	result = (PyUnicode_Compare(py_string, c_string_conv) == 0);
	Py_DECREF(c_string_conv);

	return result;
}

/**
 * Generates a hash value for a plain C pointer.
 *
 * This function is a copy of \c _Py_HashPointer from \c Objects/object.c in
 * the source code of Python's C implementation.
 */
Py_hash_t igraphmodule_Py_HashPointer(void *p) {
  Py_hash_t x;
  size_t y = (size_t)p;

  /* bottom 3 or 4 bits are likely to be 0; rotate y by 4 to avoid
   * excessive hash collisions for dicts and sets */
  y = (y >> 4) | (y << (8 * sizeof(p) - 4));
  x = (Py_hash_t)y;
  if (x == -1)
    x = -2;
  return x;
}

/**
 * @brief Initializer function that must be called from igraphmodule_init()
 *
 * Initializes borrowed references to \c None, \c True and \c False to cope
 * with the fact that \c Py_None, \c Py_False and \c Py_True are not exposed
 * in PyPy as part of the limited API.
 */
int igraphmodule_helpers_init() {
  static bool called = false;
  bool success = false;

  if (called) {
    PyErr_SetString(PyExc_RuntimeError, "igraphmodule_helpers_init() called twice");
    return 1;
  }

#ifdef PY_IGRAPH_PROVIDES_PY_NONE
  Py_None = Py_BuildValue("");
  if (Py_None == NULL) {
    goto cleanup;
  }
#endif

#ifdef PY_IGRAPH_PROVIDES_BOOL_CONSTANTS
  Py_False = Py_True = NULL;

  Py_True = PyBool_FromLong(1);
  if (Py_True == NULL) {
    goto cleanup;
  }

  Py_False = PyBool_FromLong(0);
  if (Py_False == NULL) {
    goto cleanup;
  }
#endif

  called = true;
  success = true;

#if defined(PY_IGRAPH_PROVIDES_PY_NONE) || defined(PY_IGRAPH_PROVIDES_BOOL_CONSTANTS)
cleanup:
#endif
  if (!success) {
#ifdef PY_IGRAPH_PROVIDES_PY_NONE
    Py_XDECREF(Py_None);
#endif
#ifdef PY_IGRAPH_PROVIDES_BOOL_CONSTANTS
    Py_XDECREF(Py_True);
    Py_XDECREF(Py_False);
#endif
  }

  return success ? 0 : 1;
}
