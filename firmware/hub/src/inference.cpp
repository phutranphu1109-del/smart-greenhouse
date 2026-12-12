// F03 / T04 – TinyML on the hub: int8 model from model.h, TensorFlowLite_ESP32 (TFLite Micro).
#include <TensorFlowLite_ESP32.h>
#include "tensorflow/lite/micro/micro_error_reporter.h"
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "tensorflow/lite/schema/schema_generated.h"

#include "hub.h"
#include "model.h"

// The model is tiny (3 Dense layers); 8 KB is plenty. AllocateTensors() fails if it's too small.
static const int kArenaSize = 8 * 1024;
alignas(16) static uint8_t arena[kArenaSize];
static tflite::MicroInterpreter* interpreter = nullptr;
static TfLiteTensor* input = nullptr;
static TfLiteTensor* output = nullptr;

bool inference_begin() {
  static tflite::MicroErrorReporter error_reporter;
  const tflite::Model* model = tflite::GetModel(g_model);
  if (model->version() != TFLITE_SCHEMA_VERSION) {
    Serial.printf("[ml] model schema %lu != %d\n", model->version(), TFLITE_SCHEMA_VERSION);
    return false;
  }
  // Only the 2 ops our model uses (checked with tf.lite Analyzer): smaller than AllOpsResolver.
  static tflite::MicroMutableOpResolver<2> resolver;
  resolver.AddFullyConnected();
  resolver.AddSoftmax();

  static tflite::MicroInterpreter interp(model, resolver, arena, kArenaSize, &error_reporter);
  interpreter = &interp;
  if (interpreter->AllocateTensors() != kTfLiteOk) {
    Serial.println("[ml] AllocateTensors failed (arena too small?)");
    return false;
  }
  input = interpreter->input(0);
  output = interpreter->output(0);
  Serial.printf("[ml] model %u bytes, arena used %u bytes, version %ld\n", g_model_len,
                (unsigned)interpreter->arena_used_bytes(), (long)MODEL_VERSION);
  return true;
}

int run_inference(const float raw[6], float* confidence) {
  if (!interpreter) return -1;
  // 1) normalise with the training mean/std, 2) quantise to int8 with the tensor's scale.
  for (int i = 0; i < MODEL_NUM_FEATURES; i++) {
    float x = (raw[i] - FEATURE_MEAN[i]) / FEATURE_STD[i];
    int q = (int)roundf(x / input->params.scale) + input->params.zero_point;
    input->data.int8[i] = (int8_t)constrain(q, -128, 127);
  }
  uint32_t t0 = micros();
  if (interpreter->Invoke() != kTfLiteOk) return -1;
  last_inference_us = micros() - t0;   // Ch. 4: inference time on the ESP32-S3

  int best = 0;
  for (int i = 1; i < MODEL_NUM_CLASSES; i++)
    if (output->data.int8[i] > output->data.int8[best]) best = i;
  *confidence = (output->data.int8[best] - output->params.zero_point) * output->params.scale;
  return best;
}

const char* label_name(int label) {
  return (label >= 0 && label < MODEL_NUM_CLASSES) ? MODEL_LABELS[label] : "none";
}

long model_version() { return (long)MODEL_VERSION; }
