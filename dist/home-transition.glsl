/* Motion Lab black-hole compositor.
 * Event Horizon: Copyright (c) 2025 Paul Bakaus, MIT.
 * CrazyParametricFun: Author mandubian; Copyright (c) 2017-present
 * gl-transitions contributors, MIT. The complete original source and notices
 * remain in home-transition.json and the catalog. This compositor adds a
 * chart-aligned origin, contraction, rotation and a cyan accretion treatment.
 *
 * Permission is hereby granted, free of charge, to any person obtaining a copy
 * of this software and associated documentation files (the "Software"), to deal
 * in the Software without restriction, including without limitation the rights
 * to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 * copies of the Software, and to permit persons to whom the Software is
 * furnished to do so, subject to the following conditions:
 * The above copyright notice and this permission notice shall be included in
 * all copies or substantial portions of the Software.
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 * IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 * FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 * AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 * LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 * OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
 * THE SOFTWARE.
 */
precision highp float;
varying vec2 uv;
uniform sampler2D ml_home;
uniform sampler2D ml_horizon;
uniform vec2 ml_resolution;
uniform vec2 ml_center;
uniform float ml_radius;
uniform float ml_elapsed;
uniform float progress;

vec4 getFromColor(vec2 point) {
    vec2 aspect = vec2(ml_resolution.x / ml_resolution.y, 1.0);
    vec2 delta = (point - ml_center) * aspect;
    float distance = length(delta);
    float spin = progress * progress * (3.2 + 0.24 / max(0.08, distance));
    mat2 rotation = mat2(cos(spin), -sin(spin), sin(spin), cos(spin));
    float scale = max(0.004, pow(1.0 - progress, 2.6));
    vec2 source = ml_center + (rotation * delta) / (aspect * scale);
    if (source.x < 0.0 || source.y < 0.0 || source.x > 1.0 || source.y > 1.0)
        return vec4(0.0314, 0.0392, 0.0471, 1.0);
    return texture2D(ml_home, source);
}
vec4 getToColor(vec2 point) {
    return vec4(0.0314, 0.0392, 0.0471, 1.0);
}

// Original CrazyParametricFun body is appended by the bounded GLSL host.
// Its direction is translated from (.5,.5) to the actual chart center.
vec4 transition(vec2 point);

void main() {
    vec2 aspect = vec2(ml_resolution.x / ml_resolution.y, 1.0);
    vec2 delta = (uv - ml_center) * aspect;
    float distance = length(delta);
    float forming = smoothstep(0.7, 2.05, ml_elapsed);
    float release = smoothstep(4.55, 5.0, ml_elapsed);
    float coreRadius = ml_radius * mix(1.0, 0.055, smoothstep(0.4, 1.0, progress));
    float fill = smoothstep(0.0, 0.85, ml_elapsed);
    float core = 1.0 - smoothstep(coreRadius * fill - 0.0015, coreRadius * fill + 0.0015, distance);
    float tileWidth = ml_radius * 5.8 * mix(1.0, 0.07, smoothstep(0.4, 1.0, progress));
    vec2 horizonUV = delta / max(0.005, tileWidth) + vec2(0.5);
    vec3 light = vec3(0.0);
    if (horizonUV.x > 0.0 && horizonUV.y > 0.0 && horizonUV.x < 1.0 && horizonUV.y < 1.0) {
        vec3 original = texture2D(ml_horizon, horizonUV).rgb;
        float energy = dot(original, vec3(0.3, 0.5, 0.2));
        float rim = pow(max(0.0, 1.0 - length(horizonUV - 0.5) * 2.0), 0.3);
        light = mix(vec3(0.15, 0.7, 0.85), vec3(0.72, 0.97, 1.0), smoothstep(0.35, 0.9, energy))
                * energy * 1.8 * rim * forming;
    }
    // Smooth cyan photon glow ties the original filled chart to the ray-traced
    // Event Horizon disk without adding a bright outline to the black core.
    float glow = exp(-abs(distance - coreRadius * 1.03) / max(0.001, coreRadius * 0.075));
    light += vec3(0.18, 0.76, 0.88) * glow * forming * 0.16;
    light *= smoothstep(coreRadius * 0.82, coreRadius * 0.99, distance);
    float lightAlpha = clamp(max(light.g, light.b), 0.0, 1.0);
    vec4 base = ml_elapsed < 2.05 ? vec4(0.0) : transition(uv);
    vec3 color = base.rgb * (1.0 - core) + light;
    float alpha = max(base.a, max(core, lightAlpha)) * (1.0 - release);
    gl_FragColor = vec4(color, alpha);
}
