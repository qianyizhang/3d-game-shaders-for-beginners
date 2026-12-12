precision highp float;

uniform sampler2D normalMap;
uniform sampler2D reflectionMap;
uniform sampler2D refractionMap;
uniform sampler2D flowMap;
uniform sampler2D foamMap;
uniform float waterTime;
uniform bool ripples;
uniform mat4 inverseView;
uniform vec3 impact;

#include <lab_surface>

layout(location = 0) out vec4 waterNormal;
layout(location = 1) out vec4 waterMasks;
layout(location = 2) out vec4 flowUV;

void main() {
  vec2 flow = texture(flowMap, texUV).rg * 2.0 - 1.0;
  flow *= step(vec2(0.02), abs(flow));
  vec2 advected = texUV + flow * waterTime;
  vec3 n = ripples ? tangentNormal(texture(normalMap, advected).xyz * 2.0 - 1.0) : normalize(viewNormal);
  if (ripples && impact.z >= 0.0 && impact.z < 1.35) {
    vec2 delta = (inverseView * vec4(viewPoint, 1.0)).xz - impact.xy;
    float radius = length(delta);
    float wave = radius - impact.z * 1.46;
    float slope = sin(wave * 24.0) * exp(-8.0 * wave * wave) * (1.0 - smoothstep(0.0, 1.35, impact.z));
    vec3 radial = transpose(mat3(inverseView)) * vec3(delta.x, 0.0, delta.y) / max(radius, 0.01);
    n = normalize(n + 0.32 * slope * radial);
  }
  waterNormal = vec4(n * 0.5 + 0.5, 1.0);
  waterMasks = vec4(texture(refractionMap, texUV).r, texture(reflectionMap, texUV).r,
                    texture(foamMap, advected * 0.5).r, 1.0);
  flowUV = vec4(flow * 0.5 + 0.5, fract(advected));
}
