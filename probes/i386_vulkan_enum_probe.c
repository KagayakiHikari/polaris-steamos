#define _GNU_SOURCE
#define VK_NO_PROTOTYPES
#include <vulkan/vulkan.h>

#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static PFN_vkVoidFunction load_symbol(void *handle, const char *name)
{
    void *symbol = dlsym(handle, name);
    PFN_vkVoidFunction function = NULL;
    if (symbol != NULL) {
        memcpy(&function, &symbol, sizeof(function));
    }
    return function;
}

static int check_vk_result(const char *operation, VkResult result)
{
    if (result != VK_SUCCESS) {
        fprintf(stderr, "%s failed: VkResult=%d\n", operation, (int)result);
        return 0;
    }
    return 1;
}

int main(void)
{
    void *loader = dlopen("libvulkan.so.1", RTLD_NOW | RTLD_LOCAL);
    if (loader == NULL) {
        fprintf(stderr, "dlopen(libvulkan.so.1) failed: %s\n", dlerror());
        return 1;
    }

    PFN_vkGetInstanceProcAddr get_instance_proc_addr =
        (PFN_vkGetInstanceProcAddr)load_symbol(loader, "vkGetInstanceProcAddr");
    if (get_instance_proc_addr == NULL) {
        fprintf(stderr, "dlsym(vkGetInstanceProcAddr) failed\n");
        dlclose(loader);
        return 1;
    }

    PFN_vkCreateInstance create_instance =
        (PFN_vkCreateInstance)get_instance_proc_addr(VK_NULL_HANDLE, "vkCreateInstance");
    if (create_instance == NULL) {
        fprintf(stderr, "vkGetInstanceProcAddr(vkCreateInstance) failed\n");
        dlclose(loader);
        return 1;
    }

    VkApplicationInfo application_info = {
        .sType = VK_STRUCTURE_TYPE_APPLICATION_INFO,
        .pApplicationName = "i386 Vulkan enumeration probe",
        .applicationVersion = 1,
        .pEngineName = "none",
        .engineVersion = 1,
        .apiVersion = VK_API_VERSION_1_1,
    };
    VkInstanceCreateInfo instance_info = {
        .sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,
        .pApplicationInfo = &application_info,
    };
    VkInstance instance = VK_NULL_HANDLE;
    VkResult result = create_instance(&instance_info, NULL, &instance);
    if (!check_vk_result("vkCreateInstance(Vulkan 1.1)", result)) {
        dlclose(loader);
        return 1;
    }

    PFN_vkEnumeratePhysicalDevices enumerate_physical_devices =
        (PFN_vkEnumeratePhysicalDevices)get_instance_proc_addr(
            instance, "vkEnumeratePhysicalDevices");
    PFN_vkGetPhysicalDeviceProperties get_physical_device_properties =
        (PFN_vkGetPhysicalDeviceProperties)get_instance_proc_addr(
            instance, "vkGetPhysicalDeviceProperties");
    PFN_vkDestroyInstance destroy_instance =
        (PFN_vkDestroyInstance)get_instance_proc_addr(instance, "vkDestroyInstance");
    if (enumerate_physical_devices == NULL ||
        get_physical_device_properties == NULL || destroy_instance == NULL) {
        fprintf(stderr, "vkGetInstanceProcAddr failed to resolve required instance entry points\n");
        if (destroy_instance != NULL) {
            destroy_instance(instance, NULL);
        }
        dlclose(loader);
        return 1;
    }

    uint32_t device_count = 0;
    result = enumerate_physical_devices(instance, &device_count, NULL);
    if (!check_vk_result("vkEnumeratePhysicalDevices(count)", result)) {
        destroy_instance(instance, NULL);
        dlclose(loader);
        return 1;
    }

    VkPhysicalDevice *devices = NULL;
    if (device_count != 0) {
        devices = calloc(device_count, sizeof(*devices));
        if (devices == NULL) {
            fprintf(stderr, "calloc for physical-device handles failed\n");
            destroy_instance(instance, NULL);
            dlclose(loader);
            return 1;
        }
        result = enumerate_physical_devices(instance, &device_count, devices);
        if (!check_vk_result("vkEnumeratePhysicalDevices(handles)", result)) {
            free(devices);
            destroy_instance(instance, NULL);
            dlclose(loader);
            return 1;
        }
    }

    printf("physical_device_count=%u\n", device_count);
    for (uint32_t i = 0; i < device_count; ++i) {
        VkPhysicalDeviceProperties properties;
        memset(&properties, 0, sizeof(properties));
        get_physical_device_properties(devices[i], &properties);
        printf("device[%u].name=%s\n", i, properties.deviceName);
        printf("device[%u].vendor_id=0x%04x\n", i, properties.vendorID);
        printf("device[%u].device_id=0x%04x\n", i, properties.deviceID);
        printf("device[%u].api_version=%u.%u.%u\n", i,
               VK_VERSION_MAJOR(properties.apiVersion),
               VK_VERSION_MINOR(properties.apiVersion),
               VK_VERSION_PATCH(properties.apiVersion));
    }

    free(devices);
    destroy_instance(instance, NULL);
    dlclose(loader);
    return 0;
}