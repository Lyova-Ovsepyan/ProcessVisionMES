cmake_minimum_required(VERSION 3.21)
project(ProcessVisionMES VERSION 1.1 LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)
find_package(Qt6 REQUIRED COMPONENTS Widgets Sql Charts)
find_package(OpenMP REQUIRED)
qt_add_executable(ProcessVisionMES src/main.cpp src/mainwindow.cpp src/database.cpp src/analytics.cpp src/mainwindow.h src/database.h src/analytics.h)
target_link_libraries(ProcessVisionMES PRIVATE Qt6::Widgets Qt6::Sql Qt6::Charts OpenMP::OpenMP_CXX)
target_include_directories(ProcessVisionMES PRIVATE src)
add_executable(OpenMPBenchmark src/benchmark.cpp)
target_link_libraries(OpenMPBenchmark PRIVATE OpenMP::OpenMP_CXX)
# Копируем демонстрационные данные рядом с бинарником для удобного запуска из Qt Creator.
add_custom_command(TARGET ProcessVisionMES POST_BUILD
 COMMAND ${CMAKE_COMMAND} -E make_directory "$<TARGET_FILE_DIR:ProcessVisionMES>/data"
 COMMAND ${CMAKE_COMMAND} -E copy_if_different "${CMAKE_SOURCE_DIR}/data/process.db" "$<TARGET_FILE_DIR:ProcessVisionMES>/data/process.db"
 COMMAND ${CMAKE_COMMAND} -E copy_if_different "${CMAKE_SOURCE_DIR}/data/models.json" "$<TARGET_FILE_DIR:ProcessVisionMES>/data/models.json")
