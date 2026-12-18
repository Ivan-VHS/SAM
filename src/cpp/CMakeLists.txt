cmake_minimum_required(VERSION 3.20)
project(SAMCppPolicy VERSION 1.0.0 LANGUAGES CXX)

include(CTest)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(sam_policy STATIC
    MergeQueueGate.cpp
    MergeQueueGate.hpp
)
target_include_directories(sam_policy PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})

if(MSVC)
    target_compile_options(sam_policy PRIVATE /W4 /WX /permissive-)
else()
    target_compile_options(sam_policy PRIVATE -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror)
endif()

if(BUILD_TESTING)
    add_executable(sam_policy_tests MergeQueueGateTests.cpp)
    target_link_libraries(sam_policy_tests PRIVATE sam_policy)
    if(MSVC)
        target_compile_options(sam_policy_tests PRIVATE /W4 /WX /permissive-)
    else()
        target_compile_options(sam_policy_tests PRIVATE -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror)
    endif()
    add_test(NAME sam-cpp-policy-contracts COMMAND sam_policy_tests)
endif()
