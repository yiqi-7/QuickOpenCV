cmake_minimum_required(VERSION 3.16)
project(RailVisionLab LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# 源码使用 UTF-8；MSVC 需要显式指定源文件与执行字符集。
if(MSVC)
    add_compile_options(/utf-8)
endif()

find_package(OpenCV 4 REQUIRED)
message(STATUS "OpenCV version: ${OpenCV_VERSION}")
message(STATUS "OpenCV include dirs: ${OpenCV_INCLUDE_DIRS}")

function(add_cv_example target source)
    add_executable(${target} ${source})
    target_include_directories(${target} PRIVATE ${OpenCV_INCLUDE_DIRS})
    target_link_libraries(${target} PRIVATE ${OpenCV_LIBS})
endfunction()

# 保留 QuickOpenCV 原有的 src/*.cpp 目标。
file(GLOB CV_EXAMPLE_SOURCES CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/src/*.cpp")
foreach(cv_source IN LISTS CV_EXAMPLE_SOURCES)
    get_filename_component(cv_target "${cv_source}" NAME_WE)
    add_cv_example(${cv_target} ${cv_source})
endforeach()

# 课程基础 smoke：只验证 C++ OpenCV 能创建、写入和读回一张图。
add_executable(railvision_smoke tools/railvision_smoke.cpp)
target_include_directories(railvision_smoke PRIVATE ${OpenCV_INCLUDE_DIRS})
target_link_libraries(railvision_smoke PRIVATE ${OpenCV_LIBS})

# lab.py 设置 LESSON_SOURCE 时，额外生成一个独立的学生课件目标。
# 不设置时不会改变 QuickOpenCV 原有目标，也不会把 work/ 自动加入工程。
set(LESSON_SOURCE "" CACHE FILEPATH "Optional lesson source selected by lab.py")
if(LESSON_SOURCE)
    if(NOT EXISTS "${LESSON_SOURCE}")
        message(FATAL_ERROR "LESSON_SOURCE does not exist: ${LESSON_SOURCE}")
    endif()
    add_executable(railvision_lesson "${LESSON_SOURCE}")
    target_include_directories(railvision_lesson PRIVATE ${OpenCV_INCLUDE_DIRS})
    target_link_libraries(railvision_lesson PRIVATE ${OpenCV_LIBS})
    set_target_properties(railvision_lesson PROPERTIES OUTPUT_NAME "railvision_lesson")
endif()

enable_testing()
add_test(NAME smoke COMMAND railvision_smoke)
set_tests_properties(smoke PROPERTIES WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}")
