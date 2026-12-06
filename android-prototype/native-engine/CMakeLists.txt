cmake_minimum_required(VERSION 3.24)
project(flatout2_native_android LANGUAGES C CXX)
if(NOT ANDROID OR NOT CMAKE_SYSTEM_NAME STREQUAL "Android")
  message(FATAL_ERROR "Use the Android NDK toolchain.")
endif()
if(NOT CMAKE_ANDROID_ARCH_ABI STREQUAL "arm64-v8a")
  message(FATAL_ERROR "Expected arm64-v8a.")
endif()
if(NOT DEFINED ANDROID_PLATFORM_LEVEL OR NOT "${ANDROID_PLATFORM_LEVEL}" STREQUAL "29")
  message(FATAL_ERROR "Expected explicit NDK ANDROID_PLATFORM_LEVEL=29.")
endif()
if(NOT CMAKE_ANDROID_NDK OR NOT EXISTS "${CMAKE_ANDROID_NDK}/source.properties")
  message(FATAL_ERROR "Selected NDK source.properties is unavailable.")
endif()
file(STRINGS "${CMAKE_ANDROID_NDK}/source.properties" ndk_line REGEX "^Pkg.Revision[ \t]*=")
string(REGEX REPLACE "^Pkg.Revision[ \t]*=[ \t]*" "" ndk_revision "${ndk_line}")
string(STRIP "${ndk_revision}" ndk_revision)
if(NOT ndk_revision STREQUAL "29.0.14206865")
  message(FATAL_ERROR "Expected NDK29.0.14206865; got ${ndk_revision}.")
endif()
set(PORT_SOURCE_DIR "" CACHE PATH "Original pinned PortMaster source tree")
set(PCRECOMP_RUNTIME_DIR "" CACHE PATH "Genuine compatible runtime/recomp32 directory after SDK overlay")
set(SDL2_SOURCE_DIR "" CACHE PATH "SDL2-2.32.10 extracted source")
set(SDL2_SOURCE_ARCHIVE "" CACHE FILEPATH "Pinned SDL2-2.32.10.tar.gz")
set(SDL2_LIBRARY "" CACHE FILEPATH "Prepared Android arm64 libSDL2.so")
set(FO2_GENERATED_DIR "" CACHE PATH "Actual current-EXE and D3DX generated C/header directory")
set(FO2_GENERATED_MANIFEST "" CACHE FILEPATH "Manifest of actual generated input identities and file hashes")
option(FO2_ENABLE_ENGINE_LINK "Link actual libmain.so after genuine generated input verification" OFF)
foreach(input PORT_SOURCE_DIR PCRECOMP_RUNTIME_DIR SDL2_SOURCE_DIR SDL2_SOURCE_ARCHIVE)
  if(NOT ${input} OR NOT EXISTS "${${input}}")
    message(FATAL_ERROR "Supply existing ${input}; missing inputs must not be replaced with fake headers.")
  endif()
endforeach()
find_package(Python3 3.11 REQUIRED COMPONENTS Interpreter)
# Exact compatible SDK header bytes, reconstructed from pcrecomp baseline35548b8 +14 NFS patches
# +SDK overlay from NFS commit50a2fe4. Latest pcrecomp837e037 is incompatible with this CPU model.
set(expected_types 2e1383dd4e67b0d192959ab20ecd48d281a71a9055fc96b11c37d491e1122d79)
set(expected_simd 3b893409363bd897aab32947a35330c1aa8fc6f1531bbc9e445c6578e2e31726)
foreach(header types simd)
  set(header_path "${PCRECOMP_RUNTIME_DIR}/recomp_${header}.h")
  if(NOT EXISTS "${header_path}")
    message(FATAL_ERROR "Missing compatible genuine runtime header ${header_path}")
  endif()
  file(SHA256 "${header_path}" actual_hash)
  if(NOT actual_hash STREQUAL "${expected_${header}}")
    message(FATAL_ERROR "Compatible runtime header mismatch: ${header_path}")
  endif()
endforeach()
function(fo2_checked_process label)
  execute_process(COMMAND ${ARGN} RESULT_VARIABLE result OUTPUT_VARIABLE output ERROR_VARIABLE error)
  if(NOT result EQUAL 0)
    message(FATAL_ERROR "${label}: ${output}${error}")
  endif()
  message(STATUS "${output}")
endfunction()
fo2_checked_process("Original input/SDL verification"
  "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/verify_inputs.py"
  --port "${PORT_SOURCE_DIR}" --sdl "${SDL2_SOURCE_DIR}"
  --sdl-archive "${SDL2_SOURCE_ARCHIVE}" --record "${CMAKE_CURRENT_BINARY_DIR}/verified-inputs.json")
set(staged_port "${CMAKE_CURRENT_BINARY_DIR}/staged-port")
fo2_checked_process("Audited integration staging"
  "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/stage_integration.py"
  --port "${PORT_SOURCE_DIR}" --destination "${staged_port}"
  --record "${CMAKE_CURRENT_BINARY_DIR}/staged-patches.json")
# Preserve <SDL2/SDL.h> spelling without exposing bundled Linux SDL/EGL headers.
set(sdl_layout "${CMAKE_CURRENT_BINARY_DIR}/sdl-include")
file(MAKE_DIRECTORY "${sdl_layout}")
if(EXISTS "${sdl_layout}/SDL2" OR IS_SYMLINK "${sdl_layout}/SDL2")
  file(REAL_PATH "${sdl_layout}/SDL2" actual_sdl_include)
  file(REAL_PATH "${SDL2_SOURCE_DIR}/include" expected_sdl_include)
  if(NOT actual_sdl_include STREQUAL expected_sdl_include)
    message(FATAL_ERROR "Build directory belongs to another SDL source; use a new directory.")
  endif()
else()
  file(CREATE_LINK "${SDL2_SOURCE_DIR}/include" "${sdl_layout}/SDL2" SYMBOLIC RESULT link_result)
  if(NOT link_result STREQUAL "0")
    message(FATAL_ERROR "Cannot make SDL2 header layout: ${link_result}")
  endif()
endif()
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
set(rt "${staged_port}/runtime")
set(mojo "${PORT_SOURCE_DIR}/third_party/mojoshader")
set(profile_definitions
  SUPPORT_PROFILE_ARB1=0 SUPPORT_PROFILE_ARB1_NV=0 SUPPORT_PROFILE_HLSL=0
  SUPPORT_PROFILE_METAL=0 SUPPORT_PROFILE_D3D=0 SUPPORT_PROFILE_BYTECODE=0
  SUPPORT_PROFILE_SPIRV=0 SUPPORT_PROFILE_GLSPIRV=0
  MOJOSHADER_DEPTH_CLIPPING MOJOSHADER_FLIP_RENDERTARGET)
set(runtime_definitions
  RECOMP_TLS=__thread RECOMP_TLS_STRUCT NFS_PARALLEL_GUEST
  NFS_FIXED_GUEST_BASE=0x1000000000ULL NFS_R36S NFS_GLES NFS_D3D9_BACKEND
  NFS_SDL_AUDIO FO2_ANDROID_SDL FO2_ANDROID_SDL_AUDIO
  RECOMP_STRICT_ICALL RECOMP_X87_WINDOW FO2_D3DX_LIFTED NDEBUG)
set(runtime_includes
  "${PCRECOMP_RUNTIME_DIR}" "${sdl_layout}" "${rt}/guest" "${rt}/native" "${rt}/host"
  "${rt}/d3d9_gles" "${rt}/sdk/include/win32hle"
  "${rt}/sdk/include/dxvk" "${rt}/sdk/include/dxvk/native"
  "${rt}/sdk/include/dxvk/native/windows" "${rt}/sdk/include/dxvk/native/directx")
add_library(runtime_guest_objects OBJECT "${rt}/guest/guest_runtime.cpp")
add_library(bridge_objects OBJECT "${rt}/guest/d3d9_bridge.cpp")
add_library(native_audio_objects OBJECT "${rt}/native/as2_native.c")
add_library(native_video_objects OBJECT "${rt}/native/fo2_video.c")
add_library(host_objects OBJECT "${rt}/host/main.cpp" "${CMAKE_CURRENT_SOURCE_DIR}/android_entry.cpp")
# The real host sdl_gamepad.h spells its include <SDL.h>.
target_include_directories(host_objects PRIVATE "${SDL2_SOURCE_DIR}/include")
set(runtime_targets runtime_guest_objects bridge_objects native_audio_objects native_video_objects host_objects)
foreach(target IN LISTS runtime_targets)
  target_compile_features(${target} PRIVATE c_std_11 cxx_std_17)
  set_target_properties(${target} PROPERTIES C_EXTENSIONS ON CXX_EXTENSIONS OFF)
  target_include_directories(${target} PRIVATE ${runtime_includes})
  target_compile_definitions(${target} PRIVATE ${runtime_definitions})
  target_compile_options(${target} PRIVATE -O2 -g -fno-strict-aliasing -ffp-contract=off)
endforeach()
add_library(renderer_objects OBJECT "${rt}/d3d9_gles/d3d9_gles.cpp")
target_compile_features(renderer_objects PRIVATE cxx_std_17)
set_target_properties(renderer_objects PROPERTIES CXX_EXTENSIONS OFF)
target_include_directories(renderer_objects PRIVATE ${runtime_includes} "${mojo}")
target_compile_definitions(renderer_objects PRIVATE NFS_R36S NFS_GLES FO2_ANDROID_SDL ${profile_definitions} NDEBUG)
target_compile_options(renderer_objects PRIVATE -O2 -g -fno-strict-aliasing -ffp-contract=off)
add_library(mojoshader_objects OBJECT
  "${mojo}/mojoshader.c" "${mojo}/mojoshader_common.c"
  "${mojo}/profiles/mojoshader_profile_common.c" "${mojo}/profiles/mojoshader_profile_glsl.c")
target_include_directories(mojoshader_objects PRIVATE "${mojo}")
target_compile_definitions(mojoshader_objects PRIVATE NFS_R36S NFS_GLES ${profile_definitions} NDEBUG)
target_compile_options(mojoshader_objects PRIVATE -O2 -g -fno-strict-aliasing -ffp-contract=off)
add_custom_target(native_runtime_objects DEPENDS ${runtime_targets} renderer_objects mojoshader_objects)
if(FO2_ENABLE_ENGINE_LINK)
  foreach(input FO2_GENERATED_DIR FO2_GENERATED_MANIFEST SDL2_LIBRARY)
    if(NOT ${input} OR NOT EXISTS "${${input}}")
      message(FATAL_ERROR "Full native engine requires existing ${input}.")
    endif()
  endforeach()
  file(SHA256 "${SDL2_LIBRARY}" sdl_library_sha256)
  if(NOT sdl_library_sha256 STREQUAL "50a9142f9652c791c8021af803dea1f64dcb1d58ae262a58caa089d281af9ece")
    message(FATAL_ERROR "Prepared Android libSDL2.so hash mismatch.")
  endif()
  fo2_checked_process("Genuine generated code verification"
    "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/verify_generated.py"
    --generated "${FO2_GENERATED_DIR}" --manifest "${FO2_GENERATED_MANIFEST}"
    --cmake-output "${CMAKE_CURRENT_BINARY_DIR}/generated-sources.cmake"
    --record "${CMAKE_CURRENT_BINARY_DIR}/verified-generated.json")
  include("${CMAKE_CURRENT_BINARY_DIR}/generated-sources.cmake")
  add_library(generated_guest_objects OBJECT ${FO2_VERIFIED_GENERATED_C})
  target_compile_features(generated_guest_objects PRIVATE c_std_11)
  target_include_directories(generated_guest_objects PRIVATE ${runtime_includes} "${FO2_GENERATED_DIR}")
  target_compile_definitions(generated_guest_objects PRIVATE ${runtime_definitions}
    RECOMP_LOCAL_REGS RECOMP_MEM_QUAL= NFS_X87_LOCAL NFS_X87_LW)
  target_compile_options(generated_guest_objects PRIVATE -O2 -g0 -fwrapv -fno-strict-aliasing
    -fexceptions -ffp-contract=off -fno-math-errno
    -include "${rt}/guest/arm64_guest.h")
  add_library(SDL2_android SHARED IMPORTED)
  set_target_properties(SDL2_android PROPERTIES IMPORTED_LOCATION "${SDL2_LIBRARY}")
  add_library(main SHARED
    $<TARGET_OBJECTS:runtime_guest_objects> $<TARGET_OBJECTS:bridge_objects>
    $<TARGET_OBJECTS:native_audio_objects> $<TARGET_OBJECTS:native_video_objects>
    $<TARGET_OBJECTS:host_objects> $<TARGET_OBJECTS:renderer_objects>
    $<TARGET_OBJECTS:mojoshader_objects> $<TARGET_OBJECTS:generated_guest_objects>)
  set_target_properties(main PROPERTIES LINKER_LANGUAGE CXX OUTPUT_NAME main)
  target_link_libraries(main PRIVATE SDL2_android GLESv2 EGL android log dl m)
  target_link_options(main PRIVATE -Wl,-z,defs -Wl,-z,max-page-size=16384)
endif()
