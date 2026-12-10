# Check that mote_ui builds and draws in the P5 headless simulator (05-tools/sim), unchanged.
# cmake -S test_sim -B build_sim -DLVGL_DIR=<lvgl v9.2.2> && cmake --build build_sim && build_sim/mote_sim <out dir>
cmake_minimum_required(VERSION 3.16)
project(mote_ui_sim_check C)
set(LVGL_DIR "" CACHE PATH "LVGL 9.2.2 source")
set(P5_SIM ${CMAKE_CURRENT_LIST_DIR}/../../05-tools/sim CACHE PATH "P5 simulator folder")
add_compile_definitions(LV_CONF_INCLUDE_SIMPLE)
set(LV_CONF_PATH ${P5_SIM}/lv_conf.h CACHE STRING "" FORCE)
include_directories(${P5_SIM})
add_subdirectory(${LVGL_DIR} lvgl_build EXCLUDE_FROM_ALL)
target_include_directories(lvgl PUBLIC ${P5_SIM})
add_subdirectory(${CMAKE_CURRENT_LIST_DIR}/../components/mote_core mote_core)
add_subdirectory(${CMAKE_CURRENT_LIST_DIR}/../components/mote_ui mote_ui)
# P5 main includes "ui/mote_ui.h" and "mote_hal.h": point both at the P3 headers.
file(WRITE ${CMAKE_CURRENT_BINARY_DIR}/shim/ui/mote_ui.h "#include \"${CMAKE_CURRENT_LIST_DIR}/../components/mote_ui/include/mote_ui.h\"\n")
add_executable(mote_sim ${P5_SIM}/main_headless.c)
target_include_directories(mote_sim BEFORE PRIVATE ${CMAKE_CURRENT_BINARY_DIR}/shim ${CMAKE_CURRENT_LIST_DIR}/../components/mote_ui/include)
target_link_libraries(mote_sim mote_ui m)
