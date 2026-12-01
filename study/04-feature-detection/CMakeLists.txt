cmake_minimum_required(VERSION 3.16)
project(OpenCV_CPP_Study_04_Feature_Detection LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# Source files use UTF-8.
if(MSVC)
    add_compile_options(/utf-8)
endif()

# Prefer -DOpenCV_DIR=...; otherwise use this machine's default path.
if(NOT OpenCV_DIR AND EXISTS "E:/opencv/cmake/opencv4")
    set(OpenCV_DIR "E:/opencv/cmake/opencv4")
endif()

find_package(OpenCV 4 REQUIRED COMPONENTS
    core imgproc imgcodecs highgui videoio video
    features2d flann calib3d dnn ml objdetect photo
    OPTIONAL_COMPONENTS xfeatures2d ximgproc stitching tracking optflow bgsegm xphoto)

message(STATUS "OpenCV version: ${OpenCV_VERSION}")

file(GLOB STUDY_SOURCES CONFIGURE_DEPENDS
    "${CMAKE_CURRENT_SOURCE_DIR}/code/*.cpp")

if(NOT STUDY_SOURCES)
    message(WARNING "No .cpp files found in code/")
endif()

foreach(study_source IN LISTS STUDY_SOURCES)
    get_filename_component(study_name "${study_source}" NAME_WE)
    add_executable(${study_name} ${study_source})
    target_include_directories(${study_name} PRIVATE ${OpenCV_INCLUDE_DIRS})
    target_link_libraries(${study_name} PRIVATE ${OpenCV_LIBS})
    message(STATUS "study target: ${study_name}")
endforeach()
