// Shaders of the sea lines (WebGL2), the same as luminerasardegna.it.
// Random numbers come from a texture: computed in the shader they broke the lines on some Android phones.
export const VS = '#version 300 es\nin vec2 p;void main(){gl_Position=vec4(p,0.,1.);}';
export const FS = `#version 300 es
precision highp float;precision highp int;precision highp sampler2D;out vec4 o;uniform vec2 res,c,m;uniform float t,s,dpr;uniform sampler2D sd,caso;
float h2(ivec2 i){return texelFetch(caso,i&255,0).r;}
float n(vec2 p){vec2 b=floor(p),f=p-b;ivec2 i=ivec2(b);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+ivec2(1,0)),f.x),mix(h2(i+ivec2(0,1)),h2(i+ivec2(1,1)),f.x),f.y);}
void main(){
  vec2 q=vec2(gl_FragCoord.x,res.y-gl_FragCoord.y)/dpr;vec2 u=(q-c)/s;
  float d=texture(sd,u/vec2(8.,5.)+.5).r;d+=max(0.,length(max(abs(u)-vec2(3.95,2.45),0.)));
  vec2 w=vec2(n(u*1.1+t*.03),n(u*1.1+7.-t*.025))-.5;
  float g=n(u*.55+w+t*.02),k=n(u*.7-w*1.4+3.-t*.015);
  vec3 col=mix(vec3(.60,.83,.82),vec3(.79,.91,.89),smoothstep(.15,.75,g));
  col=mix(col,vec3(.97,.90,.92),smoothstep(.45,.95,k+.18*length(u)-.12));
  col=mix(col,vec3(1.,.985,.975),.92*exp(-2.6*d));
  float mm=length(q-m)/s;
  float e=d+.34*smoothstep(0.,.9,d)*(n(u*1.5+w*2.+t*.04)-.5)+.05*(n(u*7.+t*.05)-.5)+.016*(n(u*26.)-.5)-.10*exp(-mm*mm*14.);
  float lv=sqrt(max(e,0.)+.02)*6.2-t*.035, a=abs(fract(lv)-.5), fw=fwidth(sqrt(max(e,0.)+.02)*6.2);
  float sp=mix(.3,.85,n(u*3.+5.));
  float line=(1.-smoothstep(sp*.55,sp*.55+1.,(.5-a)/max(fw,1e-4)/dpr*1.))*step(.05,d);
  col=mix(col,vec3(.12,.34,.59),line*.55);
  o=vec4(col,1.);
}`;
