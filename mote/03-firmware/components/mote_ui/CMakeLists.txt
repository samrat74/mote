# mote_ui: LVGL 9 screens. No ESP-IDF calls (interfaces.md 2).
if(DEFINED IDF_TARGET)
  idf_component_register(SRCS mote_ui.c mote_hal_weak.c INCLUDE_DIRS include REQUIRES lvgl mote_core)
else()
  # Host / simulator: the caller provides an "lvgl" target.
  add_library(mote_ui STATIC ${CMAKE_CURRENT_LIST_DIR}/mote_ui.c ${CMAKE_CURRENT_LIST_DIR}/mote_hal_weak.c)
  target_include_directories(mote_ui PUBLIC ${CMAKE_CURRENT_LIST_DIR}/include)
  target_link_libraries(mote_ui PUBLIC lvgl mote_core)
endif()
