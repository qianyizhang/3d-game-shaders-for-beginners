precision highp float;
in vec2 screenUV;
out vec4 color;
uniform sampler2D referenceFrame;
uniform sampler2D experimentFrame;

void main() {
  vec3 a = texture(referenceFrame, screenUV).rgb;
  vec3 b = texture(experimentFrame, screenUV).rgb;
  // A display-space diagnostic, after each side's own output encoding.
  vec3 d = abs(a - b);
  float amount = min(1.0, 8.0 * max(d.r, max(d.g, d.b)));
  color = vec4(vec3(amount), 1.0);
}
