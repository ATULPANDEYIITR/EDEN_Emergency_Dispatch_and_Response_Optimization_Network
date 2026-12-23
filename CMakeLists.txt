cmake_minimum_required(VERSION 3.20)

project(EDEN_Emergency_Dispatch_and_Response_Optimization_Network VERSION 0.1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_executable(eden_cpp main.cpp)
if(MSVC)
    target_compile_options(eden_cpp PRIVATE /W4 /WX)
else()
    target_compile_options(eden_cpp PRIVATE -Wall -Wextra -Wpedantic -Werror)
endif()

include(CTest)
if(BUILD_TESTING)
    add_test(NAME cpp_dispatch_self_test COMMAND eden_cpp --self-test)
endif()
