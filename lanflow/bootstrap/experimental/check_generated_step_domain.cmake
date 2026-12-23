# Opt-in cross-component check; FRONT must implement --emit-stage-steps.
cmake_minimum_required(VERSION 3.20)
foreach(v IN ITEMS FRONT CLANG OUT)
  if(NOT DEFINED ${v})
    message(FATAL_ERROR "Pass -D${v}=...")
  endif()
endforeach()
if(NOT FIXTURE)
  set(FIXTURE "${CMAKE_CURRENT_LIST_DIR}/../experimental_step_relay.lf")
endif()
file(MAKE_DIRECTORY "${OUT}")
execute_process(COMMAND "${FRONT}" "${FIXTURE}" --emit-stage-steps
  OUTPUT_FILE "${OUT}/relay.ll" COMMAND_ERROR_IS_FATAL ANY)
set(flags -O2 -std=c11 -Wall -Werror -Wno-override-module)
if(UNIX)
  list(APPEND flags -pthread)
endif()
set(suffix "")
if(WIN32)
  set(suffix ".exe")
endif()
execute_process(COMMAND "${CLANG}" ${flags}
  "${CMAKE_CURRENT_LIST_DIR}/generated_step_domain_test.c" "${OUT}/relay.ll"
  -o "${OUT}/generated-step-domain${suffix}" COMMAND_ERROR_IS_FATAL ANY)
execute_process(COMMAND "${OUT}/generated-step-domain${suffix}"
  TIMEOUT 15 COMMAND_ERROR_IS_FATAL ANY)
