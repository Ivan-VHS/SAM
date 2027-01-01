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
set_target_properties(sam_policy PROPERTIES POSITION_INDEPENDENT_CODE ON)

if(MSVC)
    target_compile_options(sam_policy PRIVATE /W4 /WX /permissive-)
else()
    target_compile_options(sam_policy PRIVATE -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror)
endif()


# Reaper native provider: the bridge translates the scalar C ABI into the
# existing SAM policy types and delegates all decisions to sam::policy.
add_library(sam_reaper_provider SHARED ReaperProvider.cpp ReaperProvider.hpp)
target_link_libraries(sam_reaper_provider PRIVATE sam_policy)
target_include_directories(sam_reaper_provider PUBLIC ${CMAKE_CURRENT_SOURCE_DIR} ${CMAKE_CURRENT_SOURCE_DIR}/../../sdk/reaper/include)
target_compile_definitions(sam_reaper_provider PRIVATE SAM_REAPER_PROVIDER_BUILD=1)
if(MSVC)
    target_compile_options(sam_reaper_provider PRIVATE /W4 /WX /permissive-)
else()
    target_compile_options(sam_reaper_provider PRIVATE -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror)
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

    add_executable(sam_reaper_provider_tests ReaperProviderTests.cpp)
    target_link_libraries(sam_reaper_provider_tests PRIVATE sam_reaper_provider)
    if(MSVC)
        target_compile_options(sam_reaper_provider_tests PRIVATE /W4 /WX /permissive-)
    else()
        target_compile_options(sam_reaper_provider_tests PRIVATE -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror)
    endif()
    add_test(NAME sam-reaper-provider-abi-v1 COMMAND sam_reaper_provider_tests)
endif()
