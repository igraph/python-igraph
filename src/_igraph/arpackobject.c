/* vim:set ts=4 sw=2 sts=2 et:  */
/*
   IGraph library.
   Copyright (C) 2007-2023  Tamas Nepusz <ntamas@gmail.com>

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

#include <limits.h>

#include "arpackobject.h"
#include "convert.h"
#include "error.h"
#include "graphobject.h"
#include "pyhelpers.h"

PyTypeObject* igraphmodule_ARPACKOptionsType;
PyObject* igraphmodule_arpack_options_default;

/**
 * \ingroup python_interface_arpack
 * \brief Allocates a new ARPACK parameters object
 */
int igraphmodule_ARPACKOptions_init(igraphmodule_ARPACKOptionsObject *self, PyObject *args, PyObject *kwds) {
  static char *kwlist[] = { NULL };

  if (!PyArg_ParseTupleAndKeywords(args, kwds, "", kwlist)) {
    return -1;
  }

  igraph_arpack_options_init(&self->params);
  igraph_arpack_options_init(&self->params_out);

  return 0;
}

/**
 * \ingroup python_interface_arpack
 * \brief Deallocates a Python representation of a given ARPACK parameters object
 */
static void igraphmodule_ARPACKOptions_dealloc(igraphmodule_ARPACKOptionsObject* self) {
  RC_DEALLOC("ARPACKOptions", self);
  PY_FREE_AND_DECREF_TYPE(self, igraphmodule_ARPACKOptionsType);
}

/** \ingroup python_interface_arpack
 * \brief Returns one of the attributes of a given ARPACK parameters object
 *
 * The closure is the name of the attribute as a C string.
 */
static PyObject* igraphmodule_ARPACKOptions_get_attribute(
  igraphmodule_ARPACKOptionsObject* self, void* closure) {
  const char* attrname = (const char*) closure;
  PyObject *result = NULL;

  if (strcmp(attrname, "bmat") == 0) {
    char buf[2] = { self->params_out.bmat[0], 0 };
    result=PyUnicode_FromString(buf);
  } else if (strcmp(attrname, "n") == 0) {
    result=PyLong_FromLong(self->params_out.n);
  } else if (strcmp(attrname, "which") == 0) {
    char buf[3] = { self->params.which[0], self->params.which[1], 0 };
    result=PyUnicode_FromString(buf);
  } else if (strcmp(attrname, "nev") == 0) {
    result=PyLong_FromLong(self->params.nev);
  } else if (strcmp(attrname, "tol") == 0) {
    result=PyFloat_FromDouble(self->params.tol);
  } else if (strcmp(attrname, "ncv") == 0) {
    result=PyLong_FromLong(self->params.ncv);
  } else if (strcmp(attrname, "ldv") == 0) {
    result=PyLong_FromLong(self->params.ldv);
  } else if (strcmp(attrname, "ishift") == 0) {
    result=PyLong_FromLong(self->params.ishift);
  } else if (strcmp(attrname, "maxiter") == 0 ||
		     strcmp(attrname, "mxiter") == 0) {
    result=PyLong_FromLong(self->params.mxiter);
  } else if (strcmp(attrname, "nb") == 0) {
    result=PyLong_FromLong(self->params.nb);
  } else if (strcmp(attrname, "mode") == 0) {
    result=PyLong_FromLong(self->params.mode);
  } else if (strcmp(attrname, "start") == 0) {
    result=PyLong_FromLong(self->params.start);
  } else if (strcmp(attrname, "sigma") == 0) {
    result=PyFloat_FromDouble((double)self->params.sigma);
  } else if (strcmp(attrname, "info") == 0) {
    result=PyLong_FromLong(self->params_out.info);
  } else if (strcmp(attrname, "iter") == 0) {
    result=PyLong_FromLong(self->params_out.iparam[2]);
  } else if (strcmp(attrname, "nconv") == 0) {
    result=PyLong_FromLong(self->params_out.iparam[4]);
  } else if (strcmp(attrname, "numop") == 0) {
    result=PyLong_FromLong(self->params_out.iparam[8]);
  } else if (strcmp(attrname, "numopb") == 0) {
    result=PyLong_FromLong(self->params_out.iparam[9]);
  } else if (strcmp(attrname, "numreo") == 0) {
    result=PyLong_FromLong(self->params_out.iparam[10]);
  } else {
    PyErr_SetString(PyExc_AttributeError, attrname);
  }
  return result;
}

/** \ingroup python_interface_arpack
 * \brief Sets one of the attributes of a given ARPACK parameters object
 *
 * The closure is the name of the attribute as a C string.
 */
static int igraphmodule_ARPACKOptions_set_attribute(
  igraphmodule_ARPACKOptionsObject* self, PyObject* value, void* closure) {
  const char* attrname = (const char*) closure;
  igraph_int_t igraph_int;

  if (value == 0) {
    PyErr_SetString(PyExc_TypeError, "Attribute cannot be deleted.");
    return -1;
  }
  if (strcmp(attrname, "maxiter") == 0 ||
      strcmp(attrname, "mxiter") == 0) {
    if (PyLong_Check(value)) {
      if (igraphmodule_PyObject_to_integer_t(value, &igraph_int)) {
        return -1;
      }

      if (igraph_int <= 0) {
        PyErr_SetString(PyExc_ValueError, "Maximum number of iterations must be positive.");
        return -1;
      }
      /* ARPACK uses int, which may be narrower than igraph_int_t */
      if (igraph_int > INT_MAX) {
        PyErr_SetString(PyExc_OverflowError, "Maximum number of iterations is too large.");
        return -1;
      }
      self->params.mxiter = (int) igraph_int;
    } else {
      PyErr_SetString(PyExc_ValueError, "Integer expected.");
      return -1;
    }
  } else if (strcmp(attrname, "tol") == 0) {
    if (PyLong_Check(value)) {
      if (igraphmodule_PyObject_to_integer_t(value, &igraph_int)) {
        return -1;
      }
      self->params.tol = igraph_int;
    } else if (PyFloat_Check(value)) {
      self->params.tol = PyFloat_AsDouble(value);
    } else {
      PyErr_SetString(PyExc_ValueError, "Integer or float expected.");
      return -1;
    }
  } else {
    PyErr_SetString(PyExc_AttributeError, attrname);
    return -1;
  }

  return 0;
}

/** \ingroup python_interface_arpack */
igraph_arpack_options_t *igraphmodule_ARPACKOptions_get(
  igraphmodule_ARPACKOptionsObject *self) {
  self->params_out = self->params;
  self->params_out.iparam[0] = self->params.ishift;
  self->params_out.iparam[2] = self->params.mxiter;
  self->params_out.iparam[3] = self->params.nb;
  self->params_out.iparam[6] = self->params.mode;
  self->params_out.lworkl = 0;
  self->params_out.info = self->params.start;

  return &self->params_out;
}

/** \ingroup python_interface_arpack
 * \brief Formats an \c igraph.ARPACKOptions object in a
 * human-consumable format.
 *
 * \return the formatted textual representation as a \c PyObject
 */
PyObject* igraphmodule_ARPACKOptions_str(igraphmodule_ARPACKOptionsObject *self) {
  return PyUnicode_FromString("ARPACK parameters");
}

/* Attributes are exposed with getters and setters instead of tp_getattr and
 * tp_setattr because PyPy does not call the latter when setting attributes. */
#define ARPACK_ATTR_RO(name) \
  { name, (getter) igraphmodule_ARPACKOptions_get_attribute, NULL, NULL, (void*) name }
#define ARPACK_ATTR_RW(name) \
  { name, (getter) igraphmodule_ARPACKOptions_get_attribute, \
    (setter) igraphmodule_ARPACKOptions_set_attribute, NULL, (void*) name }

static PyGetSetDef igraphmodule_ARPACKOptions_getseters[] = {
  ARPACK_ATTR_RO("bmat"),
  ARPACK_ATTR_RO("n"),
  ARPACK_ATTR_RO("which"),
  ARPACK_ATTR_RO("nev"),
  ARPACK_ATTR_RW("tol"),
  ARPACK_ATTR_RO("ncv"),
  ARPACK_ATTR_RO("ldv"),
  ARPACK_ATTR_RO("ishift"),
  ARPACK_ATTR_RW("maxiter"),
  ARPACK_ATTR_RW("mxiter"),
  ARPACK_ATTR_RO("nb"),
  ARPACK_ATTR_RO("mode"),
  ARPACK_ATTR_RO("start"),
  ARPACK_ATTR_RO("sigma"),
  ARPACK_ATTR_RO("info"),
  ARPACK_ATTR_RO("iter"),
  ARPACK_ATTR_RO("nconv"),
  ARPACK_ATTR_RO("numop"),
  ARPACK_ATTR_RO("numopb"),
  ARPACK_ATTR_RO("numreo"),
  { NULL }
};

#undef ARPACK_ATTR_RO
#undef ARPACK_ATTR_RW

PyDoc_STRVAR(
  igraphmodule_ARPACKOptions_doc,
  "Class representing the parameters of the ARPACK module.\n\n"
  "ARPACK is a Fortran implementation of the implicitly restarted\n"
  "Arnoldi method, an algorithm for calculating some of the\n"
  "eigenvalues and eigenvectors of a given matrix. igraph uses this\n"
  "package occasionally, and this class can be used to fine-tune the\n"
  "behaviour of ARPACK in such cases.\n\n"
  "The class has several attributes which are not documented here,\n"
  "since they are usually of marginal use to the ordinary user.\n"
  "See the source code of the original ARPACK Fortran package\n"
  "(especially the file C{dsaupd.f}) for a detailed explanation of the\n"
  "parameters. Only the most basic attributes are explained here. Most\n"
  "of them are read only unless stated otherwise.\n\n"
  " - C{bmat}: type of the eigenproblem solved. C{'I'} means standard\n"
  "   eigenproblem (A*x = lambda*x), C{'G'} means generalized\n"
  "   eigenproblem (A*x = lambda*B*x).\n\n"
  " - C{n}: dimension of the eigenproblem\n\n"
  " - C{tol}: precision. If less than or equal to zero, the standard\n"
  "   machine precision is used as computed by the LAPACK utility\n"
  "   called C{dlamch}. This can be modified.\n\n"
  " - C{mxiter}: maximum number of update iterations to take. This\n"
  "   can be modified. You can also use C{maxiter}.\n\n"
  " - C{iter}: actual number of update iterations taken\n\n"
  " - C{numop}: total number of OP*x operations\n\n"
  " - C{numopb}: total number of B*x operations if C{bmat} is C{'G'}\n\n"
  " - C{numreo}: total number of steps of re-orthogonalization\n\n"
);

int igraphmodule_ARPACKOptions_register_type() {
  PyType_Slot slots[] = {
    { Py_tp_init, igraphmodule_ARPACKOptions_init },
    { Py_tp_dealloc, igraphmodule_ARPACKOptions_dealloc },
    { Py_tp_getset, igraphmodule_ARPACKOptions_getseters },
    { Py_tp_str, igraphmodule_ARPACKOptions_str },
    { Py_tp_doc, (void*) igraphmodule_ARPACKOptions_doc },
    { 0 }
  };

  PyType_Spec spec = {
    "igraph.ARPACKOptions",                     /* name */
    sizeof(igraphmodule_ARPACKOptionsObject),   /* basicsize */
    0,                                          /* itemsize */
    Py_TPFLAGS_DEFAULT | Py_TPFLAGS_BASETYPE,   /* flags */
    slots,                                      /* slots */
  };

  igraphmodule_ARPACKOptionsType = (PyTypeObject*) PyType_FromSpec(&spec);
  return igraphmodule_ARPACKOptionsType == 0;
}
