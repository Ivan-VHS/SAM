#ifndef IVHS_POLYGLOT_H
#define IVHS_POLYGLOT_H

#include <stddef.h>
#include <stdint.h>

#if defined(_WIN32) && defined(IVHS_POLYGLOT_SHARED)
#  if defined(IVHS_POLYGLOT_BUILD)
#    define IVHS_API __declspec(dllexport)
#  else
#    define IVHS_API __declspec(dllimport)
#  endif
#else
#  define IVHS_API
#endif

#if defined(_WIN32)
#  define IVHS_PLUGIN_EXPORT __declspec(dllexport)
#elif defined(__GNUC__) || defined(__clang__)
#  define IVHS_PLUGIN_EXPORT __attribute__((visibility("default")))
#else
#  define IVHS_PLUGIN_EXPORT
#endif

#ifdef __cplusplus
extern "C" {
#endif

#define IVHS_POLYGLOT_ABI_VERSION 1u
#define IVHS_POLYGLOT_MODULE_MAGIC 0x49564853u
#define IVHS_POLYGLOT_PLUGIN_SYMBOL "ivhs_polyglot_plugin_v1"
#define IVHS_POLYGLOT_ERROR_CAPACITY 192u

typedef int32_t ivhs_status;
enum {
    IVHS_STATUS_OK = 0,
    IVHS_STATUS_INVALID_ARGUMENT = 1,
    IVHS_STATUS_OUT_OF_MEMORY = 2,
    IVHS_STATUS_ABI_MISMATCH = 3,
    IVHS_STATUS_DUPLICATE_MODULE = 4,
    IVHS_STATUS_MODULE_NOT_FOUND = 5,
    IVHS_STATUS_FUNCTION_NOT_FOUND = 6,
    IVHS_STATUS_ARITY_MISMATCH = 7,
    IVHS_STATUS_MODULE_FAILURE = 8,
    IVHS_STATUS_LIBRARY_FAILURE = 9,
    IVHS_STATUS_SYMBOL_NOT_FOUND = 10
};

typedef struct ivhs_error {
    int32_t code;
    char message[IVHS_POLYGLOT_ERROR_CAPACITY];
} ivhs_error;

typedef enum ivhs_value_kind {
    IVHS_VALUE_NULL = 0,
    IVHS_VALUE_BOOL = 1,
    IVHS_VALUE_I64 = 2,
    IVHS_VALUE_U64 = 3,
    IVHS_VALUE_F64 = 4,
    IVHS_VALUE_BYTES = 5,
    IVHS_VALUE_HANDLE = 6
} ivhs_value_kind;

typedef struct ivhs_bytes {
    const uint8_t *data;
    size_t size;
} ivhs_bytes;

typedef struct ivhs_handle {
    void *value;
    uint64_t type_id;
} ivhs_handle;

typedef struct ivhs_value {
    uint32_t kind;
    uint32_t flags;
    union {
        uint8_t boolean_value;
        int64_t i64;
        uint64_t u64;
        double f64;
        ivhs_bytes bytes;
        ivhs_handle handle;
    } as;
} ivhs_value;

typedef struct ivhs_context ivhs_context;

typedef ivhs_status (*ivhs_invoke_fn)(
    void *module_state,
    const ivhs_value *arguments,
    size_t argument_count,
    ivhs_value *result,
    ivhs_error *error);

typedef struct ivhs_function {
    const char *name;
    uint32_t min_arity;
    uint32_t max_arity;
    ivhs_invoke_fn invoke;
} ivhs_function;

typedef void (*ivhs_module_shutdown_fn)(void *module_state);

typedef struct ivhs_module {
    uint32_t magic;
    uint32_t abi_version;
    uint32_t struct_size;
    uint32_t reserved;
    const char *name;
    void *state;
    size_t function_count;
    const ivhs_function *functions;
    ivhs_module_shutdown_fn shutdown;
} ivhs_module;

typedef const ivhs_module *(*ivhs_plugin_query_fn)(void);

IVHS_API ivhs_context *ivhs_context_create(ivhs_error *error);
IVHS_API void ivhs_context_destroy(ivhs_context *context);
IVHS_API ivhs_status ivhs_register_module(ivhs_context *context, const ivhs_module *module, ivhs_error *error);
IVHS_API ivhs_status ivhs_load_module(ivhs_context *context, const char *library_path, ivhs_error *error);
IVHS_API ivhs_status ivhs_unload_module(ivhs_context *context, const char *module_name, ivhs_error *error);
IVHS_API ivhs_status ivhs_call(
    ivhs_context *context,
    const char *module_name,
    const char *function_name,
    const ivhs_value *arguments,
    size_t argument_count,
    ivhs_value *result,
    ivhs_error *error);
IVHS_API const char *ivhs_status_string(ivhs_status status);

#ifdef __cplusplus
}
#endif

#endif /* IVHS_POLYGLOT_H */
