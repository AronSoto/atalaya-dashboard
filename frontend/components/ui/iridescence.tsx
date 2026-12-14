"use client";

import { useEffect, useRef } from "react";

const VERTEX = `
attribute vec2 position;
varying vec2 vUv;
void main(){
  vUv = (position + 1.0) * 0.5;
  gl_Position = vec4(position, 0.0, 1.0);
}`;

const FRAGMENT = `
precision highp float;
varying vec2 vUv;
uniform float uTime;
uniform vec3  uColor;
uniform vec3  uResolution;
uniform vec2  uMouse;
uniform float uAmplitude;
uniform float uSpeed;
uniform float uMono;

void main(){
  float mr = min(uResolution.x, uResolution.y);
  vec2 uv = (vUv.xy * 2.0 - 1.0) * uResolution.xy / mr;
  uv += (uMouse - vec2(0.5)) * uAmplitude;

  float d = -uTime * 0.5 * uSpeed;
  float a = 0.0;
  for (float i = 0.0; i < 8.0; ++i) {
    a += cos(i - d - a * uv.x);
    d += sin(uv.y * i + a);
  }
  d += uTime * 0.5 * uSpeed;
  vec3 col = vec3(cos(uv * vec2(d, a)) * 0.6 + 0.4, cos(a + d) * 0.5 + 0.5);
  col = cos(col * cos(vec3(d, a, 2.5)) * 0.5 + 0.5);

  // El arcoíris nace AQUÍ, no en uColor: multiplicar por un gris casi no
  // desatura. Se colapsa a luminancia y luego se tiñe, así que se conserva la
  // estructura iridiscente pero en escala de grises.
  float lum = dot(col, vec3(0.2126, 0.7152, 0.0722));
  col = mix(col, vec3(lum), uMono) * uColor;

  gl_FragColor = vec4(col, 1.0);
}`;

/** Casi blanco: el shader multiplica por este color, así que con [1,1,1] sale
 *  un arcoíris. Con un gris muy claro queda una iridiscencia en escala de grises. */
/* 0,46 y no más: por encima de un gris 118 el texto blanco del panel baja de
   4,5:1. Medido sobre el pico real del shader, no estimado. */
const MONO_TINT: [number, number, number] = [0.46, 0.46, 0.48];

function compile(gl: WebGLRenderingContext, type: number, src: string): WebGLShader | null {
  const sh = gl.createShader(type);
  if (!sh) return null;
  gl.shaderSource(sh, src);
  gl.compileShader(sh);
  if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
    gl.deleteShader(sh);
    return null;
  }
  return sh;
}

export function Iridescence({
  color = MONO_TINT,
  speed = 0.7,
  amplitude = 0.12,
  mono = true,
  className,
}: {
  color?: [number, number, number];
  speed?: number;
  amplitude?: number;
  /** `false` devuelve el arcoíris original del shader. */
  mono?: boolean;
  className?: string;
}) {
  const hostRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return;
    // lienzo propio por ejecución: React reusaba el nodo con el contexto ya perdido
    const canvas = document.createElement("canvas");
    canvas.className = "block h-full w-full";

    const gl = canvas.getContext("webgl", {
      antialias: false,
      alpha: false,
      powerPreference: "low-power",
    });
    // Sin contexto queda el degradado CSS del contenedor: no se rompe nada.
    if (!gl) return;

    const vs = compile(gl, gl.VERTEX_SHADER, VERTEX);
    const fs = compile(gl, gl.FRAGMENT_SHADER, FRAGMENT);
    if (!vs || !fs) return;

    const prog = gl.createProgram();
    if (!prog) return;
    gl.attachShader(prog, vs);
    gl.attachShader(prog, fs);
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return;
    gl.useProgram(prog);
    host.appendChild(canvas);

    // Un triángulo que cubre el viewport, en vez de dos que forman un quad.
    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const posLoc = gl.getAttribLocation(prog, "position");
    gl.enableVertexAttribArray(posLoc);
    gl.vertexAttribPointer(posLoc, 2, gl.FLOAT, false, 0, 0);

    const u = {
      time: gl.getUniformLocation(prog, "uTime"),
      color: gl.getUniformLocation(prog, "uColor"),
      res: gl.getUniformLocation(prog, "uResolution"),
      mouse: gl.getUniformLocation(prog, "uMouse"),
      amp: gl.getUniformLocation(prog, "uAmplitude"),
      speed: gl.getUniformLocation(prog, "uSpeed"),
      mono: gl.getUniformLocation(prog, "uMono"),
    };

    const mouse = [0.5, 0.5];
    let lost = false;

    /** `false` si el host todavía no tiene caja: dibujar entonces congelaría un
        buffer de 1px hasta el siguiente evento de tamaño. */
    function resize(): boolean {
      const cw = host!.clientWidth;
      const ch = host!.clientHeight;
      if (cw === 0 || ch === 0) return false;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const w = Math.round(cw * dpr);
      const h = Math.round(ch * dpr);
      if (canvas!.width !== w || canvas!.height !== h) {
        canvas!.width = w;
        canvas!.height = h;
        gl!.viewport(0, 0, w, h);
      }
      return true;
    }

    function draw(t: number) {
      if (lost) return;
      if (!resize()) return;
      gl!.uniform1f(u.time, t * 0.001);
      gl!.uniform1f(u.speed, speed);
      gl!.uniform1f(u.amp, amplitude);
      gl!.uniform1f(u.mono, mono ? 1 : 0);
      gl!.uniform3f(u.color, color[0], color[1], color[2]);
      gl!.uniform3f(u.res, canvas!.width, canvas!.height, canvas!.width / canvas!.height);
      gl!.uniform2f(u.mouse, mouse[0], mouse[1]);
      gl!.drawArrays(gl!.TRIANGLES, 0, 3);
    }

    draw(0); // un fotograma siempre, aunque nunca se anime

    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let raf = 0;
    const loop = (t: number) => {
      draw(t);
      raf = requestAnimationFrame(loop);
    };
    const start = () => {
      if (!raf && !reduce && !lost) raf = requestAnimationFrame(loop);
    };
    const stop = () => {
      if (raf) {
        cancelAnimationFrame(raf);
        raf = 0;
      }
    };
    start();

    // Un shader a pantalla completa quemando GPU en una pestaña de fondo se nota
    // en la batería.
    const onVisibility = () => (document.hidden ? stop() : start());
    document.addEventListener("visibilitychange", onVisibility);

    const onMove = (e: MouseEvent) => {
      const r = host!.getBoundingClientRect();
      mouse[0] = (e.clientX - r.left) / r.width;
      mouse[1] = 1 - (e.clientY - r.top) / r.height;
    };
    host.addEventListener("mousemove", onMove);

    // Pasa de verdad al suspender el portátil.
    const onLost = (e: Event) => {
      e.preventDefault();
      lost = true;
      stop();
      canvas.remove(); // perdido se pinta blanco y tapa el degradado
    };
    canvas.addEventListener("webglcontextlost", onLost);

    // El ResizeObserver se entrega dentro del ciclo de fotogramas; `resize` de
    // window no. Con los dos, el lienzo recupera su tamaño aunque el navegador
    // tenga el bucle pausado (pestaña de fondo, reduced-motion).
    const onResize = () => draw(performance.now());
    window.addEventListener("resize", onResize);
    const ro = new ResizeObserver(onResize);
    ro.observe(host);

    return () => {
      stop();
      ro.disconnect();
      window.removeEventListener("resize", onResize);
      document.removeEventListener("visibilitychange", onVisibility);
      host.removeEventListener("mousemove", onMove);
      canvas.removeEventListener("webglcontextlost", onLost);
      gl.getExtension("WEBGL_lose_context")?.loseContext();
      canvas.remove();
    };
  }, [color, speed, amplitude, mono]);

  return (
    <div
      ref={hostRef}
      aria-hidden
      className={className}
      // Degradado de reserva: se ve si WebGL no arranca o se pierde el contexto.
      style={{ background: "linear-gradient(135deg,#1a1a1a,#3d3d3d 45%,#0b0b0b)" }}
    />
  );
}
