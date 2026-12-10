cmake_minimum_required(VERSION 3.21)
project(UA_ALERT LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)
find_package(Qt6 6.5 REQUIRED COMPONENTS Widgets Network WebEngineWidgets)
qt_add_executable(UA-ALERT WIN32
    main.cpp
)
target_link_libraries(UA-ALERT PRIVATE
    Qt6::Widgets
    Qt6::Network
    Qt6::WebEngineWidgets
)
