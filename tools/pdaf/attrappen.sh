#!/bin/sh
# Attrappen für die GPU-/Fenster-Bibliotheken, die libgoog_pdaf2_core.so als NEEDED führt, aber im
# Pfad PdafInitialize/PdafFrameToDefocus/PdafDestroy für die GN1 nicht aufruft (REA K.6e §8).
# Jede Funktion meldet ihren ersten Aufruf auf stderr. Aufruf: attrappen.sh <ndk-clang> <zielordner>
set -eu
CC=$1; Z=$2; W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
mk() {	# mk <lib> <symbol...>
	lib=$1; shift
	{
		echo '#include <stdio.h>'
		echo 'static void melde(const char *n) { fprintf(stderr, "pdaf-attrappe: %s\n", n); }'
		for s in "$@"; do
			r=0; [ "$s" = eglGetError ] && r=0x3001	# EGL_NOT_INITIALIZED
			echo "long $s(void) { static int n; if (!n++) melde(\"$s\"); return $r; }"
		done
	} > "$W/$lib.c"
	"$CC" -shared -fPIC -O2 -Wl,-soname,$lib.so -o "$Z/$lib.so" "$W/$lib.c"
}
mkdir -p "$Z"
mk libEGL eglBindAPI eglChooseConfig eglCreateContext eglCreatePbufferSurface eglDestroyContext \
	eglDestroySurface eglGetCurrentContext eglGetCurrentDisplay eglGetDisplay eglGetError \
	eglGetProcAddress eglInitialize eglMakeCurrent eglQueryString
mk libGLESv2 glAttachShader glBindBuffer glBindFramebuffer glBindTexture glBufferData glBufferSubData \
	glClear glCompileShader glCreateProgram glCreateShader glDeleteBuffers glDeleteFramebuffers \
	glDeleteProgram glDeleteShader glDeleteTextures glFinish glFlush glFramebufferTexture2D \
	glGenBuffers glGenFramebuffers glGenTextures glGetError glGetIntegerv glGetProgramInfoLog \
	glGetProgramiv glGetShaderInfoLog glGetShaderiv glGetString glGetUniformLocation glLinkProgram \
	glShaderSource glTexParameteri glTexSubImage2D glUseProgram glViewport
mk libnativewindow AHardwareBuffer_describe
mk libsync
