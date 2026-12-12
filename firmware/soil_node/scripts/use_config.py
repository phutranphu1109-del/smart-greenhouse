# F01 / T06, F08 / T14 (build helper) – pick include/config.h if it exists, else config.example.h.
# __has_include("config.h") can't be used: ESP-IDF puts many folders with their own config.h
# on the include path, so it is always "true" and finds the wrong file.
import os

Import("env")

if os.path.exists(os.path.join(env.subst("$PROJECT_DIR"), "include", "config.h")):
    env.Append(CPPDEFINES=["USE_LOCAL_CONFIG"])
    print("using include/config.h")
else:
    print("include/config.h not found -> using include/config.example.h")
