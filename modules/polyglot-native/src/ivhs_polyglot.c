#include "ivhs_polyglot.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#if defined(_WIN32)
#  define WIN32_LEAN_AND_MEAN
#  include <windows.h>
typedef HMODULE ivhs_library;
#else
#  include <dlfcn.h>
typedef void *ivhs_library;
#endif

typedef struct ivhs_module_entry {
    const ivhs_module *module;
    ivhs_library library;
} ivhs_module_entry;

struct ivhs_context {
    ivhs_module_entry *entries;
    size_t count;
    size_t capacity;
};

static void ivhs_set_error(ivhs_error *error, ivhs_status code, const char *message)
{
    if (error == NULL) return;
    error->code = code;
    if (message == NULL) {
        error->message[0] = '\0';
        return;
    }
    (void)snprintf(error->message, sizeof(error->message), "%s", message);
}

static void ivhs_clear_error(ivhs_error *error)
{
    ivhs_set_error(error, IVHS_STATUS_OK, "");
}

static int ivhs_valid_name(const char *name)
{
    return name != NULL && name[0] != '\0';
}

static ivhs_status ivhs_validate_module(const ivhs_module *module, ivhs_error *error)
{
    size_t i, j;

    if (module == NULL) {
        ivhs_set_error(error, IVHS_STATUS_INVALID_ARGUMENT, "Module descriptor is null.");
        return IVHS_STATUS_INVALID_ARGUMENT;
    }
    if (module->magic != IVHS_POLYGLOT_MODULE_MAGIC ||
        module->abi_version != IVHS_POLYGLOT_ABI_VERSION ||
        module->struct_size < (uint32_t)sizeof(ivhs_module)) {
        ivhs_set_error(error, IVHS_STATUS_ABI_MISMATCH,
                       "Module ABI version or descriptor layout is incompatible.");
        return IVHS_STATUS_ABI_MISMATCH;
    }
    if (!ivhs_valid_name(module->name) || module->functions == NULL ||
        module->function_count == 0u ||
        module->function_count > (SIZE_MAX / sizeof(*module->functions))) {
        ivhs_set_error(error, IVHS_STATUS_INVALID_ARGUMENT, "Module descriptor is incomplete.");
        return IVHS_STATUS_INVALID_ARGUMENT;
    }

    for (i = 0u; i < module->function_count; ++i) {
        const ivhs_function *function = &module->functions[i];
        if (!ivhs_valid_name(function->name) || function->invoke == NULL ||
            function->min_arity > function->max_arity) {
            ivhs_set_error(error, IVHS_STATUS_INVALID_ARGUMENT,
                           "Module contains an invalid function descriptor.");
            return IVHS_STATUS_INVALID_ARGUMENT;
        }
    }
    for (i = 0u; i < module->function_count; ++i) {
        for (j = i + 1u; j < module->function_count; ++j) {
            if (strcmp(module->functions[i].name, module->functions[j].name) == 0) {
                ivhs_set_error(error, IVHS_STATUS_INVALID_ARGUMENT,
                               "Module contains duplicate function names.");
                return IVHS_STATUS_INVALID_ARGUMENT;
            }
        }
    }
    return IVHS_STATUS_OK;
}

static int ivhs_value_is_valid(const ivhs_value *value)
{
    if (value == NULL || value->flags != 0u || value->kind > IVHS_VALUE_HANDLE) return 0;
    if (value->kind == IVHS_VALUE_BOOL && value->as.boolean_value > 1u) return 0;
    if (value->kind == IVHS_VALUE_BYTES && value->as.bytes.size > 0u &&
        value->as.bytes.data == NULL) return 0;
    return 1;
}

static void ivhs_library_close(ivhs_library library)
{
    if (library == NULL) return;
#if defined(_WIN32)
    (void)FreeLibrary(library);
#else
    (void)dlclose(library);
#endif
}

static ivhs_status ivhs_register_internal(
    ivhs_context *context, const ivhs_module *module, ivhs_library library, ivhs_error *error)
{
    size_t i, next_capacity;
    ivhs_module_entry *grown;
    ivhs_status status;

    if (context == NULL) {
        ivhs_set_error(error, IVHS_STATUS_INVALID_ARGUMENT, "Context is null.");
        return IVHS_STATUS_INVALID_ARGUMENT;
    }
    status = ivhs_validate_module(module, error);
    if (status != IVHS_STATUS_OK) return status;

    for (i = 0u; i < context->count; ++i) {
        if (strcmp(context->entries[i].module->name, module->name) == 0) {
            ivhs_set_error(error, IVHS_STATUS_DUPLICATE_MODULE,
                           "A module with this name is already registered.");
            return IVHS_STATUS_DUPLICATE_MODULE;
        }
    }

    if (context->count == context->capacity) {
        next_capacity = context->capacity == 0u ? 4u : context->capacity * 2u;
        if (next_capacity < context->capacity ||
            next_capacity > (SIZE_MAX / sizeof(*context->entries))) {
            ivhs_set_error(error, IVHS_STATUS_OUT_OF_MEMORY, "Module registry capacity overflow.");
            return IVHS_STATUS_OUT_OF_MEMORY;
        }
        grown = (ivhs_module_entry *)realloc(context->entries,
                                              next_capacity * sizeof(*context->entries));
        if (grown == NULL) {
            ivhs_set_error(error, IVHS_STATUS_OUT_OF_MEMORY, "Could not grow the module registry.");
            return IVHS_STATUS_OUT_OF_MEMORY;
        }
        context->entries = grown;
        context->capacity = next_capacity;
    }

    context->entries[context->count].module = module;
    context->entries[context->count].library = library;
    context->count += 1u;
    ivhs_clear_error(error);
    return IVHS_STATUS_OK;
}

ivhs_context *ivhs_context_create(ivhs_error *error)
{
    ivhs_context *context = (ivhs_context *)calloc(1u, sizeof(*context));
    if (context == NULL) {
        ivhs_set_error(error, IVHS_STATUS_OUT_OF_MEMORY, "Could not allocate a polyglot context.");
        return NULL;
    }
    ivhs_clear_error(error);
    return context;
}

void ivhs_context_destroy(ivhs_context *context)
{
    size_t i;
    if (context == NULL) return;
    for (i = context->count; i > 0u; --i) {
        ivhs_module_entry *entry = &context->entries[i - 1u];
        if (entry->module != NULL && entry->module->shutdown != NULL)
            entry->module->shutdown(entry->module->state);
        ivhs_library_close(entry->library);
    }
    free(context->entries);
    free(context);
}

ivhs_status ivhs_register_module(
    ivhs_context *context, const ivhs_module *module, ivhs_error *error)
{
    return ivhs_register_internal(context, module, NULL, error);
}

ivhs_status ivhs_load_module(
    ivhs_context *context, const char *library_path, ivhs_error *error)
{
    ivhs_library library;
    ivhs_plugin_query_fn query = NULL;
    const ivhs_module *module;

    if (context == NULL || !ivhs_valid_name(library_path)) {
        ivhs_set_error(error, IVHS_STATUS_INVALID_ARGUMENT,
                       "Context and library path are required.");
        return IVHS_STATUS_INVALID_ARGUMENT;
    }

#if defined(_WIN32)
    library = LoadLibraryA(library_path);
    if (library == NULL) {
        ivhs_set_error(error, IVHS_STATUS_LIBRARY_FAILURE, "LoadLibraryA could not open the module.");
        return IVHS_STATUS_LIBRARY_FAILURE;
    }
    query = (ivhs_plugin_query_fn)(uintptr_t)GetProcAddress(library, IVHS_POLYGLOT_PLUGIN_SYMBOL);
#else
    library = dlopen(library_path, RTLD_NOW | RTLD_LOCAL);
    if (library == NULL) {
        const char *detail = dlerror();
        ivhs_set_error(error, IVHS_STATUS_LIBRARY_FAILURE,
                       detail != NULL ? detail : "dlopen could not open the module.");
        return IVHS_STATUS_LIBRARY_FAILURE;
    }
    {
        void *symbol = dlsym(library, IVHS_POLYGLOT_PLUGIN_SYMBOL);
        if (sizeof(query) == sizeof(symbol)) (void)memcpy(&query, &symbol, sizeof(query));
    }
#endif

    if (query == NULL) {
        ivhs_library_close(library);
        ivhs_set_error(error, IVHS_STATUS_SYMBOL_NOT_FOUND,
                       "The plugin entry point ivhs_polyglot_plugin_v1 was not found.");
        return IVHS_STATUS_SYMBOL_NOT_FOUND;
    }
    module = query();
    if (module == NULL) {
        ivhs_library_close(library);
        ivhs_set_error(error, IVHS_STATUS_ABI_MISMATCH,
                       "The plugin entry point returned no module descriptor.");
        return IVHS_STATUS_ABI_MISMATCH;
    }
    {
        ivhs_status status = ivhs_register_internal(context, module, library, error);
        if (status != IVHS_STATUS_OK) ivhs_library_close(library);
        return status;
    }
}

ivhs_status ivhs_unload_module(
    ivhs_context *context, const char *module_name, ivhs_error *error)
{
    size_t i;
    if (context == NULL || !ivhs_valid_name(module_name)) {
        ivhs_set_error(error, IVHS_STATUS_INVALID_ARGUMENT,
                       "Context and module name are required.");
        return IVHS_STATUS_INVALID_ARGUMENT;
    }
    for (i = 0u; i < context->count; ++i) {
        ivhs_module_entry *entry = &context->entries[i];
        if (strcmp(entry->module->name, module_name) == 0) {
            if (entry->module->shutdown != NULL)
                entry->module->shutdown(entry->module->state);
            ivhs_library_close(entry->library);
            if (i + 1u < context->count)
                (void)memmove(&context->entries[i], &context->entries[i + 1u],
                              (context->count - i - 1u) * sizeof(*context->entries));
            context->count -= 1u;
            ivhs_clear_error(error);
            return IVHS_STATUS_OK;
        }
    }
    ivhs_set_error(error, IVHS_STATUS_MODULE_NOT_FOUND, "Module is not registered.");
    return IVHS_STATUS_MODULE_NOT_FOUND;
}

ivhs_status ivhs_call(
    ivhs_context *context, const char *module_name, const char *function_name,
    const ivhs_value *arguments, size_t argument_count, ivhs_value *result, ivhs_error *error)
{
    size_t i, j;
    if (context == NULL || !ivhs_valid_name(module_name) ||
        !ivhs_valid_name(function_name) || result == NULL ||
        (argument_count > 0u && arguments == NULL)) {
        ivhs_set_error(error, IVHS_STATUS_INVALID_ARGUMENT, "Call arguments are incomplete.");
        return IVHS_STATUS_INVALID_ARGUMENT;
    }

    (void)memset(result, 0, sizeof(*result));
    ivhs_clear_error(error);
    for (i = 0u; i < argument_count; ++i) {
        if (!ivhs_value_is_valid(&arguments[i])) {
            ivhs_set_error(error, IVHS_STATUS_INVALID_ARGUMENT,
                           "An input value has an invalid kind, flags or byte view.");
            return IVHS_STATUS_INVALID_ARGUMENT;
        }
    }

    for (i = 0u; i < context->count; ++i) {
        const ivhs_module *module = context->entries[i].module;
        if (strcmp(module->name, module_name) != 0) continue;

        for (j = 0u; j < module->function_count; ++j) {
            const ivhs_function *function = &module->functions[j];
            ivhs_status status;
            if (strcmp(function->name, function_name) != 0) continue;
            if (argument_count < (size_t)function->min_arity ||
                argument_count > (size_t)function->max_arity) {
                ivhs_set_error(error, IVHS_STATUS_ARITY_MISMATCH,
                               "Function argument count is outside its declared range.");
                return IVHS_STATUS_ARITY_MISMATCH;
            }
            status = function->invoke(module->state, arguments, argument_count, result, error);
            if (status == IVHS_STATUS_OK && !ivhs_value_is_valid(result)) {
                (void)memset(result, 0, sizeof(*result));
                ivhs_set_error(error, IVHS_STATUS_MODULE_FAILURE,
                               "The native module returned an invalid value.");
                return IVHS_STATUS_MODULE_FAILURE;
            }
            if (status != IVHS_STATUS_OK && (error == NULL || error->code == IVHS_STATUS_OK))
                ivhs_set_error(error, status, "The native module returned an error.");
            return status;
        }
        ivhs_set_error(error, IVHS_STATUS_FUNCTION_NOT_FOUND,
                       "Function is not exported by this module.");
        return IVHS_STATUS_FUNCTION_NOT_FOUND;
    }
    ivhs_set_error(error, IVHS_STATUS_MODULE_NOT_FOUND, "Module is not registered.");
    return IVHS_STATUS_MODULE_NOT_FOUND;
}

const char *ivhs_status_string(ivhs_status status)
{
    switch (status) {
    case IVHS_STATUS_OK: return "ok";
    case IVHS_STATUS_INVALID_ARGUMENT: return "invalid argument";
    case IVHS_STATUS_OUT_OF_MEMORY: return "out of memory";
    case IVHS_STATUS_ABI_MISMATCH: return "ABI mismatch";
    case IVHS_STATUS_DUPLICATE_MODULE: return "duplicate module";
    case IVHS_STATUS_MODULE_NOT_FOUND: return "module not found";
    case IVHS_STATUS_FUNCTION_NOT_FOUND: return "function not found";
    case IVHS_STATUS_ARITY_MISMATCH: return "arity mismatch";
    case IVHS_STATUS_MODULE_FAILURE: return "module failure";
    case IVHS_STATUS_LIBRARY_FAILURE: return "library failure";
    case IVHS_STATUS_SYMBOL_NOT_FOUND: return "symbol not found";
    default: return "unknown status";
    }
}
