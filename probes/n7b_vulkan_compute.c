#define _POSIX_C_SOURCE 200809L
#define _GNU_SOURCE
#include <vulkan/vulkan.h>
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define COUNT 256u
#define TOTAL_WORDS (COUNT * 2u)
#define QUALCOMM_VENDOR_ID 0x5143u
#define WAIT_NS 10000000000ull

static int fail(const char *where, VkResult rc) {
    fprintf(stderr, "FAIL %s VkResult=%d\n", where, (int)rc);
    return 1;
}

static int contains_ci(const char *text, const char *needle) {
    size_t n = strlen(needle);
    if (!text || !needle || !n) return 0;
    for (const char *p = text; *p; ++p) if (!strncasecmp(p, needle, n)) return 1;
    return 0;
}

#define VK_TRY(expr) do { VkResult _r = (expr); if (_r != VK_SUCCESS) return fail(#expr, _r); } while (0)

static int has_extension(VkPhysicalDevice dev, const char *name) {
    uint32_t n = 0;
    if (vkEnumerateDeviceExtensionProperties(dev, NULL, &n, NULL) != VK_SUCCESS) return 0;
    VkExtensionProperties *p = calloc(n ? n : 1, sizeof(*p));
    if (!p) return 0;
    int found = 0;
    if (vkEnumerateDeviceExtensionProperties(dev, NULL, &n, p) == VK_SUCCESS)
        for (uint32_t i = 0; i < n; ++i) if (!strcmp(p[i].extensionName, name)) found = 1;
    free(p);
    return found;
}

static uint32_t fnv1a_words(const uint32_t *p, uint32_t n) {
    uint32_t h = 2166136261u;
    for (uint32_t i = 0; i < n; ++i)
        for (unsigned b = 0; b < 4; ++b) { h ^= (p[i] >> (8u * b)) & 0xffu; h *= 16777619u; }
    return h;
}

static unsigned char *read_spirv(const char *path, size_t *size_out) {
    FILE *f = fopen(path, "rb");
    if (!f) { fprintf(stderr, "FAIL open SPIR-V %s: %s\n", path, strerror(errno)); return NULL; }
    if (fseek(f, 0, SEEK_END) || (*size_out = (size_t)ftell(f)) == 0 || (*size_out & 3u) || fseek(f, 0, SEEK_SET)) {
        fprintf(stderr, "FAIL invalid SPIR-V file size\n"); fclose(f); return NULL;
    }
    unsigned char *buf = malloc(*size_out);
    if (!buf || fread(buf, 1, *size_out, f) != *size_out) {
        fprintf(stderr, "FAIL read SPIR-V\n"); free(buf); fclose(f); return NULL;
    }
    fclose(f);
    if (*(uint32_t *)buf != 0x07230203u) { fprintf(stderr, "FAIL SPIR-V magic\n"); free(buf); return NULL; }
    return buf;
}

int main(int argc, char **argv) {
    if (argc != 2) { fprintf(stderr, "usage: %s shader.spv\n", argv[0]); return 2; }
    const char *icd = getenv("VK_ICD_FILENAMES");
    printf("VK_ICD_FILENAMES=%s\n", icd ? icd : "(unset)");
    if (!icd || !strstr(icd, "freedreno")) { fprintf(stderr, "FAIL explicit Turnip ICD selection missing\n"); return 3; }

    uint32_t loader_version = VK_API_VERSION_1_0;
    PFN_vkEnumerateInstanceVersion enum_version = (PFN_vkEnumerateInstanceVersion)vkGetInstanceProcAddr(VK_NULL_HANDLE, "vkEnumerateInstanceVersion");
    if (enum_version && enum_version(&loader_version) != VK_SUCCESS) { fprintf(stderr, "FAIL enumerate loader version\n"); return 4; }
    printf("VULKAN_LOADER_VERSION=%u.%u.%u\n", VK_VERSION_MAJOR(loader_version), VK_VERSION_MINOR(loader_version), VK_VERSION_PATCH(loader_version));
    if (VK_VERSION_MAJOR(loader_version) < 1 || (VK_VERSION_MAJOR(loader_version) == 1 && VK_VERSION_MINOR(loader_version) < 1)) {
        fprintf(stderr, "FAIL Vulkan 1.1 loader required\n"); return 5;
    }

    VkApplicationInfo app = { .sType = VK_STRUCTURE_TYPE_APPLICATION_INFO,
        .pApplicationName = "N7B deterministic compute", .applicationVersion = 1,
        .pEngineName = "none", .engineVersion = 1, .apiVersion = VK_API_VERSION_1_1 };
    VkInstanceCreateInfo ici = { .sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO, .pApplicationInfo = &app };
    VkInstance instance = VK_NULL_HANDLE;
    VK_TRY(vkCreateInstance(&ici, NULL, &instance));

    uint32_t device_count = 0;
    VK_TRY(vkEnumeratePhysicalDevices(instance, &device_count, NULL));
    if (!device_count) { fprintf(stderr, "FAIL no Vulkan physical devices\n"); return 6; }
    VkPhysicalDevice *devices = calloc(device_count, sizeof(*devices));
    if (!devices) return 7;
    VK_TRY(vkEnumeratePhysicalDevices(instance, &device_count, devices));

    VkPhysicalDevice selected = VK_NULL_HANDLE;
    VkPhysicalDeviceProperties selected_props = {0};
    VkPhysicalDeviceDriverProperties selected_driver = { .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DRIVER_PROPERTIES };
    for (uint32_t i = 0; i < device_count; ++i) {
        VkPhysicalDeviceProperties p;
        vkGetPhysicalDeviceProperties(devices[i], &p);
        printf("PHYSICAL_DEVICE[%u]=%s vendor=0x%04x device=0x%04x api=%u.%u.%u\n", i, p.deviceName,
               p.vendorID, p.deviceID, VK_VERSION_MAJOR(p.apiVersion), VK_VERSION_MINOR(p.apiVersion), VK_VERSION_PATCH(p.apiVersion));
        int driver_props_ok = (VK_VERSION_MAJOR(p.apiVersion) > 1 ||
            (VK_VERSION_MAJOR(p.apiVersion) == 1 && VK_VERSION_MINOR(p.apiVersion) >= 2) ||
            has_extension(devices[i], VK_KHR_DRIVER_PROPERTIES_EXTENSION_NAME));
        if (!driver_props_ok || p.vendorID != QUALCOMM_VENDOR_ID || !strstr(p.deviceName, "630")) continue;
        VkPhysicalDeviceDriverProperties dp = { .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DRIVER_PROPERTIES };
        VkPhysicalDeviceProperties2 p2 = { .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2, .pNext = &dp };
        vkGetPhysicalDeviceProperties2(devices[i], &p2);
        if (!contains_ci(dp.driverName, "turnip") && !contains_ci(dp.driverInfo, "turnip")) continue;
        selected = devices[i]; selected_props = p; selected_driver = dp; break;
    }
    free(devices);
    if (selected == VK_NULL_HANDLE) { fprintf(stderr, "FAIL no Qualcomm Adreno 630 Turnip device selected\n"); return 8; }
    printf("VULKAN_DEVICE_NAME=%s\nVULKAN_VENDOR_ID=0x%04x\nVULKAN_DEVICE_ID=0x%04x\n", selected_props.deviceName, selected_props.vendorID, selected_props.deviceID);
    printf("VULKAN_DEVICE_API=%u.%u.%u\nVULKAN_DRIVER_NAME=%s\nVULKAN_DRIVER_INFO=%s\nVULKAN_DRIVER_ID=%d\n",
        VK_VERSION_MAJOR(selected_props.apiVersion), VK_VERSION_MINOR(selected_props.apiVersion), VK_VERSION_PATCH(selected_props.apiVersion),
        selected_driver.driverName, selected_driver.driverInfo, (int)selected_driver.driverID);

    printf("COMPUTE_SHADER_FEATURE=CORE_REQUIRED_BY_VULKAN\n");

    uint32_t qcount = 0, qfamily = UINT32_MAX;
    vkGetPhysicalDeviceQueueFamilyProperties(selected, &qcount, NULL);
    VkQueueFamilyProperties *qprops = calloc(qcount ? qcount : 1, sizeof(*qprops));
    if (!qprops) return 10;
    vkGetPhysicalDeviceQueueFamilyProperties(selected, &qcount, qprops);
    for (uint32_t i = 0; i < qcount; ++i) if (qprops[i].queueCount && (qprops[i].queueFlags & VK_QUEUE_COMPUTE_BIT)) { qfamily = i; break; }
    free(qprops);
    if (qfamily == UINT32_MAX) { fprintf(stderr, "FAIL no compute queue family\n"); return 11; }
    float priority = 1.0f;
    VkDeviceQueueCreateInfo qci = { .sType = VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,
        .queueFamilyIndex = qfamily, .queueCount = 1, .pQueuePriorities = &priority };
    VkDeviceCreateInfo dci = { .sType = VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO, .queueCreateInfoCount = 1,
        .pQueueCreateInfos = &qci };
    VkDevice device = VK_NULL_HANDLE;
    VK_TRY(vkCreateDevice(selected, &dci, NULL, &device));
    VkQueue queue = VK_NULL_HANDLE;
    vkGetDeviceQueue(device, qfamily, 0, &queue);
    printf("COMPUTE_QUEUE_FAMILY=%u\nLOGICAL_DEVICE_CREATED=YES\n", qfamily);

    size_t spirv_size = 0;
    unsigned char *spirv = read_spirv(argv[1], &spirv_size);
    if (!spirv) return 12;
    VkShaderModuleCreateInfo smci = { .sType = VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,
        .codeSize = spirv_size, .pCode = (const uint32_t *)spirv };
    VkShaderModule shader = VK_NULL_HANDLE;
    VK_TRY(vkCreateShaderModule(device, &smci, NULL, &shader));
    free(spirv);
    printf("SHADER_MODULE_CREATED=YES SPIRV_BYTES=%zu\n", spirv_size);

    VkDescriptorSetLayoutBinding slb = { .binding = 0, .descriptorType = VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,
        .descriptorCount = 1, .stageFlags = VK_SHADER_STAGE_COMPUTE_BIT };
    VkDescriptorSetLayoutCreateInfo slci = { .sType = VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,
        .bindingCount = 1, .pBindings = &slb };
    VkDescriptorSetLayout set_layout = VK_NULL_HANDLE;
    VK_TRY(vkCreateDescriptorSetLayout(device, &slci, NULL, &set_layout));
    VkPipelineLayoutCreateInfo plci = { .sType = VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,
        .setLayoutCount = 1, .pSetLayouts = &set_layout };
    VkPipelineLayout pipeline_layout = VK_NULL_HANDLE;
    VK_TRY(vkCreatePipelineLayout(device, &plci, NULL, &pipeline_layout));
    VkPipelineShaderStageCreateInfo stage = { .sType = VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,
        .stage = VK_SHADER_STAGE_COMPUTE_BIT, .module = shader, .pName = "main" };
    VkComputePipelineCreateInfo cpci = { .sType = VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO,
        .stage = stage, .layout = pipeline_layout };
    VkPipeline pipeline = VK_NULL_HANDLE;
    VK_TRY(vkCreateComputePipelines(device, VK_NULL_HANDLE, 1, &cpci, NULL, &pipeline));
    printf("COMPUTE_PIPELINE_CREATED=YES\n");

    VkBufferCreateInfo bci = { .sType = VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,
        .size = TOTAL_WORDS * sizeof(uint32_t), .usage = VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,
        .sharingMode = VK_SHARING_MODE_EXCLUSIVE };
    VkBuffer buffer = VK_NULL_HANDLE;
    VK_TRY(vkCreateBuffer(device, &bci, NULL, &buffer));
    VkMemoryRequirements req;
    vkGetBufferMemoryRequirements(device, buffer, &req);
    VkPhysicalDeviceMemoryProperties mp;
    vkGetPhysicalDeviceMemoryProperties(selected, &mp);
    uint32_t mem_type = UINT32_MAX;
    VkMemoryPropertyFlags chosen_flags = 0;
    for (int pass = 0; pass < 2 && mem_type == UINT32_MAX; ++pass)
        for (uint32_t i = 0; i < mp.memoryTypeCount; ++i) {
            VkMemoryPropertyFlags f = mp.memoryTypes[i].propertyFlags;
            if ((req.memoryTypeBits & (1u << i)) && (f & VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT) &&
                (!pass ? (f & VK_MEMORY_PROPERTY_HOST_COHERENT_BIT) : 1)) { mem_type = i; chosen_flags = f; break; }
        }
    if (mem_type == UINT32_MAX) { fprintf(stderr, "FAIL no host-visible storage memory type\n"); return 13; }
    VkMemoryAllocateInfo mai = { .sType = VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,
        .allocationSize = req.size, .memoryTypeIndex = mem_type };
    VkDeviceMemory memory = VK_NULL_HANDLE;
    VK_TRY(vkAllocateMemory(device, &mai, NULL, &memory));
    VK_TRY(vkBindBufferMemory(device, buffer, memory, 0));
    void *mapped = NULL;
    VK_TRY(vkMapMemory(device, memory, 0, VK_WHOLE_SIZE, 0, &mapped));
    uint32_t *words = mapped;
    for (uint32_t i = 0; i < COUNT; ++i) { words[i] = i; words[COUNT + i] = 0xdeadbeefu; }
    if (!(chosen_flags & VK_MEMORY_PROPERTY_HOST_COHERENT_BIT)) {
        VkMappedMemoryRange range = { .sType = VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE,
            .memory = memory, .offset = 0, .size = VK_WHOLE_SIZE };
        VK_TRY(vkFlushMappedMemoryRanges(device, 1, &range));
    }
    printf("BUFFER_ALLOCATED=YES HOST_VISIBLE=YES HOST_COHERENT=%s\n",
        (chosen_flags & VK_MEMORY_PROPERTY_HOST_COHERENT_BIT) ? "YES" : "NO");

    VkDescriptorPoolSize dps = { .type = VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, .descriptorCount = 1 };
    VkDescriptorPoolCreateInfo dpci = { .sType = VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,
        .maxSets = 1, .poolSizeCount = 1, .pPoolSizes = &dps };
    VkDescriptorPool pool = VK_NULL_HANDLE;
    VK_TRY(vkCreateDescriptorPool(device, &dpci, NULL, &pool));
    VkDescriptorSetAllocateInfo dsai = { .sType = VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,
        .descriptorPool = pool, .descriptorSetCount = 1, .pSetLayouts = &set_layout };
    VkDescriptorSet set = VK_NULL_HANDLE;
    VK_TRY(vkAllocateDescriptorSets(device, &dsai, &set));
    VkDescriptorBufferInfo dbi = { .buffer = buffer, .offset = 0, .range = bci.size };
    VkWriteDescriptorSet wds = { .sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,
        .dstSet = set, .dstBinding = 0, .descriptorCount = 1,
        .descriptorType = VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, .pBufferInfo = &dbi };
    vkUpdateDescriptorSets(device, 1, &wds, 0, NULL);

    VkCommandPoolCreateInfo cpoci = { .sType = VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,
        .queueFamilyIndex = qfamily };
    VkCommandPool cmd_pool = VK_NULL_HANDLE;
    VK_TRY(vkCreateCommandPool(device, &cpoci, NULL, &cmd_pool));
    VkCommandBufferAllocateInfo cbai = { .sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,
        .commandPool = cmd_pool, .level = VK_COMMAND_BUFFER_LEVEL_PRIMARY, .commandBufferCount = 1 };
    VkCommandBuffer cmd = VK_NULL_HANDLE;
    VK_TRY(vkAllocateCommandBuffers(device, &cbai, &cmd));
    VkCommandBufferBeginInfo cbbi = { .sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,
        .flags = VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT };
    VK_TRY(vkBeginCommandBuffer(cmd, &cbbi));
    vkCmdBindPipeline(cmd, VK_PIPELINE_BIND_POINT_COMPUTE, pipeline);
    vkCmdBindDescriptorSets(cmd, VK_PIPELINE_BIND_POINT_COMPUTE, pipeline_layout, 0, 1, &set, 0, NULL);
    vkCmdDispatch(cmd, COUNT / 64u, 1, 1);
    VkMemoryBarrier barrier = { .sType = VK_STRUCTURE_TYPE_MEMORY_BARRIER,
        .srcAccessMask = VK_ACCESS_SHADER_WRITE_BIT, .dstAccessMask = VK_ACCESS_HOST_READ_BIT };
    vkCmdPipelineBarrier(cmd, VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT, VK_PIPELINE_STAGE_HOST_BIT,
        0, 1, &barrier, 0, NULL, 0, NULL);
    VK_TRY(vkEndCommandBuffer(cmd));
    VkFenceCreateInfo fci = { .sType = VK_STRUCTURE_TYPE_FENCE_CREATE_INFO };
    VkFence fence = VK_NULL_HANDLE;
    VK_TRY(vkCreateFence(device, &fci, NULL, &fence));
    VkSubmitInfo si = { .sType = VK_STRUCTURE_TYPE_SUBMIT_INFO,
        .commandBufferCount = 1, .pCommandBuffers = &cmd };
    VK_TRY(vkQueueSubmit(queue, 1, &si, fence));
    printf("QUEUE_SUBMIT=PASS\n");
    VkResult wait_result = vkWaitForFences(device, 1, &fence, VK_TRUE, WAIT_NS);
    if (wait_result != VK_SUCCESS) return fail("vkWaitForFences", wait_result);
    printf("GPU_COMPLETION=PASS fence=SIGNALED\n");
    if (!(chosen_flags & VK_MEMORY_PROPERTY_HOST_COHERENT_BIT)) {
        VkMappedMemoryRange range = { .sType = VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE,
            .memory = memory, .offset = 0, .size = VK_WHOLE_SIZE };
        VK_TRY(vkInvalidateMappedMemoryRanges(device, 1, &range));
    }
    uint32_t mismatches = 0;
    uint32_t expected[COUNT];
    for (uint32_t i = 0; i < COUNT; ++i) {
        expected[i] = i * 3u + 7u;
        if (words[COUNT + i] != expected[i]) ++mismatches;
    }
    uint32_t expected_hash = fnv1a_words(expected, COUNT);
    uint32_t observed_hash = fnv1a_words(words + COUNT, COUNT);
    static const uint32_t samples[] = { 0u, 1u, 63u, 127u, 255u };
    for (size_t s = 0; s < sizeof(samples)/sizeof(samples[0]); ++s) {
        uint32_t i = samples[s];
        printf("ELEMENT[%u] expected=%u observed=%u result=%s\n", i, expected[i], words[COUNT+i],
            expected[i] == words[COUNT+i] ? "PASS" : "FAIL");
    }
    printf("READBACK_COUNT=%u\nMISMATCHES=%u\nEXPECTED_FNV1A32=%08x\nOBSERVED_FNV1A32=%08x\n",
        COUNT, mismatches, expected_hash, observed_hash);
    if (mismatches || expected_hash != observed_hash) { fprintf(stderr, "GPU_OUTPUT_COMPARE=FAIL\n"); return 14; }
    printf("GPU_OUTPUT_COMPARE=PASS\nN7B_VULKAN_HARDWARE_COMPUTE_PASS\n");

    vkUnmapMemory(device, memory);
    vkDestroyFence(device, fence, NULL);
    vkDestroyCommandPool(device, cmd_pool, NULL);
    vkDestroyDescriptorPool(device, pool, NULL);
    vkDestroyBuffer(device, buffer, NULL);
    vkFreeMemory(device, memory, NULL);
    vkDestroyPipeline(device, pipeline, NULL);
    vkDestroyPipelineLayout(device, pipeline_layout, NULL);
    vkDestroyDescriptorSetLayout(device, set_layout, NULL);
    vkDestroyShaderModule(device, shader, NULL);
    vkDestroyDevice(device, NULL);
    vkDestroyInstance(instance, NULL);
    return 0;
}
