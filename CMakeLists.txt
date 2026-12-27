# Builds the C++ tests of mods/beastmaster: the real Lua files, run by EMF's Lua host against a fake game.
# The host comes from EMF at the commit external/emf is pinned to; nothing else of EMF is built.
cmake_minimum_required(VERSION 3.24)
project(beastmaster_tests LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
if(NOT MSVC)
  message(FATAL_ERROR "The tests need MSVC (EMF's Lua host is a Windows program): run scripts\\dev.cmd cmake ...")
endif()

set(EMF_DIR ${CMAKE_SOURCE_DIR}/external/emf CACHE PATH "A checkout of EMF")
if(NOT EXISTS ${EMF_DIR}/src/lua_host/host.h)
  message(FATAL_ERROR "No EMF in ${EMF_DIR}: run git submodule update --init --depth 1")
endif()
file(STRINGS ${EMF_DIR}/VERSION EMF_VERSION LIMIT_COUNT 1)
add_compile_options(/permissive- /utf-8 /EHsc)

# Lua, compiled as C++ as EMF does: a Lua error is a C++ exception
file(GLOB LUA_SOURCES ${EMF_DIR}/third_party/lua/*.c)
set_source_files_properties(${LUA_SOURCES} PROPERTIES LANGUAGE CXX COMPILE_OPTIONS "/TP;/FI${EMF_DIR}/src/lua_host/lua_files.h")
add_library(lua54 STATIC ${LUA_SOURCES} ${EMF_DIR}/src/lua_host/lua_files.cpp)
target_include_directories(lua54 PUBLIC ${EMF_DIR}/third_party/lua)
target_compile_options(lua54 PRIVATE /W0)

file(GLOB HOST_SOURCES ${EMF_DIR}/src/lua_host/*.cpp)
list(FILTER HOST_SOURCES EXCLUDE REGEX "lua_files\\.cpp$|dllmain|lua_mod\\.cpp$")
add_library(lua_host STATIC ${HOST_SOURCES} ${EMF_DIR}/src/core/json.cpp ${EMF_DIR}/src/core/manifest.cpp)
target_include_directories(lua_host PUBLIC ${EMF_DIR}/src ${EMF_DIR}/sdk/include)
target_link_libraries(lua_host PUBLIC lua54)

add_executable(beastmaster_tests tests/test_main.cpp tests/test_beastmaster.cpp)
target_include_directories(beastmaster_tests PRIVATE tests ${EMF_DIR}/third_party/doctest ${EMF_DIR})
target_compile_definitions(beastmaster_tests PRIVATE EMF_SOURCE_DIR="${CMAKE_SOURCE_DIR}" EMF_VERSION="${EMF_VERSION}")
target_compile_options(beastmaster_tests PRIVATE /bigobj /O1)
target_link_libraries(beastmaster_tests PRIVATE lua_host)
