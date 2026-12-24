import React from "react";
import { AbsoluteFill, Audio, interpolate, Easing, Freeze, OffthreadVideo, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { FingerCard } from "./components/Pointer";
import { FlyIn, flyShake } from "./components/Depth";
import { AllOrNothing, ContinueScreen, Escalate, GlassCrack, HabitGrid, ProgressBar, shakeAt, ThoughtBubble, ZigzagChart } from "./components/Fun";
import { Counter, DarkPill, FreezeOverlay, KineticWord, NotesCard, SearchBar, ZoomCardTitle, zoomCardScale } from "./components/Dark";
import type { Beat, Storyboard, StylePreset, TitleBeat, WordsBeat, Zoom } from "./types";
import { PRESETS, CARD_LOOKS } from "./styles";
import { FxLookCtx } from "./fxlook";
import { loadFonts } from "./fonts";
import { Captions } from "./components/Captions";
import { TitleText } from "./components/TitleText";
import { ChecklistCard, CommentCard, FloatingImages, FollowCard, PromptCard } from "./components/Cards";
import { EmojiPop, PhotoPop, PopText, StackLabels, VolgStempel } from "./components/Pops";
import { camFx, faceAt, FX_TYPES, FxLayer } from "./components/Fx";
import type { FxBeat } from "./types";
import { SeasonLayer } from "./components/Seasonal";
import { ChartCard, CutawayLayer, HookTitle, MeterGraphic, PersonaLabel, personaTransform, SceneLayer } from "./components/Scenes";

loadFonts();

const SFX_LEAD: Record<string, number> = { whoosh: 0.1, riser: 0.86 };
// beats die bovenin of schermvullend staan: de hook-titel maakt dan even plaats
const HOOK_YIELD = ["prompt", "chart", "linechart", "checklist", "headlines", "cutaway", "scene", "title", "words", "cover", "glass", "papercut",
  "uiworld", "pullback", "greenscreen", "couchwall", "framebreak", "orbit", "phone", "comment", "follow", "volgstempel", "persona"];
// Volume per geluid (Wes, dag 22: "geluidseffecten mogen iets zachter" -> alles ±30% zachter dan eerst).
// Per video of template nog zachter/harder met "sfxVolume" (vermenigvuldiger, standaard 1).
const SFX_VOL: Record<string, number> = { riser: 0.25, boom: 0.38, click: 0.28, crack: 0.42, arcade: 0.3, error: 0.26, rumble: 0.5, tick: 0.2 };
const SFX_DEFAULT = 0.32;

const zoomAt = (zooms: Zoom[], t: number) => {
  let z = 1;
  for (const zm of zooms) {
    const to = zm.to ?? 1.08;
    if (t < zm.start || t > zm.end + 0.25) continue;
    if (zm.ease === "punch") {
      const a = interpolate(t, [zm.start, zm.start + 0.16], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
      const b = interpolate(t, [zm.end, zm.end + 0.2], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.cubic) });
      z += (to - 1) * a * b;
    } else {
      const a = interpolate(t, [zm.start, zm.end], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.sin) });
      const b = interpolate(t, [zm.end, zm.end + 0.25], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.cubic) });
      z += (to - 1) * a * b;
    }
  }
  return z;
};

const active = (b: Beat, t: number) => t >= b.start && t < b.end;

const Grain: React.FC<{ amount: number }> = ({ amount }) => {
  const frame = useCurrentFrame();
  if (!amount) return null;
  return (
    <svg width="1080" height="1920" style={{ position: "absolute", inset: 0, opacity: amount, mixBlendMode: "overlay" }}>
      <filter id="g">
        <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed={frame % 50} />
        <feColorMatrix type="saturate" values="0" />
      </filter>
      <rect width="100%" height="100%" filter="url(#g)" />
    </svg>
  );
};

const Title: React.FC<{ beat: TitleBeat | WordsBeat; s: StylePreset }> = ({ beat, s }) => (
  <TitleText
    lines={beat.lines}
    start={beat.start}
    y={beat.y ?? 250}
    align={beat.align ?? "center"}
    color={s.titleColor}
    accent={s.accent}
    kicker={beat.type === "title" ? beat.kicker : undefined}
    timecode={beat.type === "title" ? beat.timecode : undefined}
  />
);

export const Main: React.FC<Storyboard> = (sb) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const s: StylePreset = { ...(PRESETS[sb.style] ?? PRESETS.wesbuilt), ...(CARD_LOOKS[(sb as any).cardLook ?? "licht"] ?? {}), ...(sb.overrides ?? {}) };
  const now = sb.beats.filter((b) => active(b, t));
  const titleBeats = now.filter((b): b is TitleBeat => b.type === "title");
  const behind = titleBeats.filter((b) => b.behind && sb.person);
  const front = [
    ...titleBeats.filter((b) => !(b.behind && sb.person)),
    ...now.filter((b): b is WordsBeat => b.type === "words"),
  ];
  const solid = behind.some((b) => b.background === "solid");
  const z = zoomAt(sb.zooms ?? [], t);
  const pers = personaTransform(sb.beats, t);
  const lv = (sb.cutLevels ?? []).find((c) => t >= c.start && t < c.end);
  const cf = camFx(sb, t); // digitale zoom / zoom-through cut
  // schok in beeld bij een harde impact: beeld schiet 3 frames omlaag en veert terug (geen zoom, dus geen invloed op geluid)
  const hit = sb.beats.find((b) => b.type === "pop" && (b as any).hard && t >= b.start && t < b.start + 0.2);
  const jolt = hit ? Math.sin(((t - hit.start) / 0.2) * Math.PI) * 14 * (1 - (t - hit.start) / 0.2) : 0;
  const videoStyle: React.CSSProperties = {
    width: "100%",
    height: "100%",
    objectFit: "cover",
    filter: s.filter + (pers?.filter ?? "") + (cf.blur ? ` blur(${cf.blur.toFixed(1)}px)` : "") +
      // grade: per tijdvak een extra filter, bv. de "oude ik" grauw in een tweegesprek
      (((sb as any).grade ?? []).find((g: any) => t >= g.start && t < g.end)?.filter ? " " + ((sb as any).grade.find((g: any) => t >= g.start && t < g.end).filter) : ""),
    transform: `translateY(${jolt}px) scale(${z * (pers?.scale ?? 1) * (lv?.scale ?? 1) * cf.scale * (jolt ? 1.02 : 1)}) rotate(${pers?.rotate ?? 0}deg)`,
    transformOrigin: cf.origin ?? (lv ? `${lv.ox}px ${lv.oy}px` : "50% 42%"),
  };
  const cap = sb.captions ?? {};
  const capStyle: StylePreset = cap.style ? { ...s, ...(PRESETS[cap.style] ?? {}) } : s;

  return (
    <FxLookCtx.Provider value={(sb as any).fxLook ?? {}}>
    <AbsoluteFill style={{ background: "#000", transform: (() => { const [ax, ay] = shakeAt(now as any[], t); const [bx, by] = flyShake(now as any[], t); const sx = ax + bx, sy = ay + by; return sx || sy ? `translate(${sx}px, ${sy}px) scale(1.03)` : undefined; })() }}>
      {/* virtuele camera: vaste uitsnede per shot (multicam uit één opname) */}
      {(() => {
        const shot = (sb.camShots ?? []).find((c) => t >= c.start && t < c.end);
        // split-screen (Wes 2026-11-10): uitleg bovenin op zwart, jij onderin in een afgerond kader rond je gezicht
        const split = ((sb as any).split ?? []).find((c: { start: number; end: number }) => t >= c.start && t < c.end);
        // E · reality-tv bevriezing: beeld staat stil, zwart-wit, zoomt langzaam in op je gezicht
        const frz = now.find((b) => (b as any).type === "freeze") as any;
        if (frz) {
          const zf = interpolate(t, [frz.start, frz.start + 0.45], [1, frz.zoom ?? 1.18], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
          const [fx0, fy0, fw0, fh0] = faceAt(sb, frz.start);
          return (
            <AbsoluteFill style={{ transform: `scale(${zf})`, transformOrigin: `${fx0 + fw0 / 2}px ${fy0 + fh0 / 2}px` }}>
              <Freeze frame={Math.round(frz.start * fps)}>
                <OffthreadVideo src={staticFile(`p/${sb.video}`)} muted style={{ ...videoStyle, transform: undefined, filter: `${s.filter} grayscale(1) contrast(1.18)` }} />
              </Freeze>
              {/* geluid loopt door terwijl het beeld stilstaat (Wes 2026-11-30: "mijn tekst gewoon door laten lopen") */}
              <OffthreadVideo src={staticFile(`p/${sb.video}`)} style={{ position: "absolute", width: 2, height: 2, opacity: 0 }} />
            </AbsoluteFill>
          );
        }
        // F · uitzoomen naar kaart: video krimpt tot afgeronde kaart op een wazige, donkere achtergrond
        const zc = now.find((b) => (b as any).type === "zoomcard") as any;
        if (zc) {
          const k = zoomCardScale(zc, t);
          const W = 1080 * k, H = 1920 * k, top = (zc.cardY ?? 470) * ((1 - k) / (1 - (zc.scale ?? 0.68))) ;
          return (
            <AbsoluteFill>
              <OffthreadVideo src={staticFile(`p/${sb.video}`)} muted style={{ ...videoStyle, filter: `${s.filter} blur(30px) brightness(0.4)`, transform: "scale(1.15)" }} />
              <div style={{ position: "absolute", left: (1080 - W) / 2, top, width: W, height: H, borderRadius: 48 * (1 - k) / 0.32, overflow: "hidden", boxShadow: "0 40px 90px rgba(0,0,0,0.6)", border: k < 0.99 ? "2px solid rgba(163,180,98,0.6)" : undefined }}>
                <OffthreadVideo src={staticFile(`p/${sb.video}`)} style={{ ...videoStyle, width: 1080, height: 1920, transform: `scale(${k})`, transformOrigin: "0 0" }} />
              </div>
            </AbsoluteFill>
          );
        }
        if (split) {
          const [fx, fy, fw, fh] = faceAt(sb, t);
          const W = 1000, H = 800, k = 0.95;
          const cx = fx + fw / 2, cy = fy + fh * 0.5;
          return (
            <div style={{ position: "absolute", left: 40, top: 1000, width: W, height: H, borderRadius: 36, overflow: "hidden", boxShadow: "0 0 0 2px rgba(163,180,98,0.55), 0 30px 60px rgba(0,0,0,0.6)" }}>
              <div style={{ position: "absolute", left: 0, top: 0, width: 1080, height: 1920, transformOrigin: "0 0", transform: `translate(${Math.min(0, Math.max(W - 1080 * k, W / 2 - cx * k))}px, ${Math.min(0, Math.max(H - 1920 * k, H / 2 - cy * k))}px) scale(${k})` }}>
                <OffthreadVideo src={staticFile(`p/${sb.video}`)} style={{ width: "100%", height: "100%", objectFit: "cover", filter: s.filter }} />
              </div>
            </div>
          );
        }
        return (
          <AbsoluteFill
            style={shot ? { transform: `translate(${shot.tx}px, ${shot.ty}px) scale(${shot.scale})`, transformOrigin: "0 0" } : undefined}
          >
            <OffthreadVideo src={staticFile(`p/${sb.video}`)} style={videoStyle} />
            {/* zoomstrepen: uitvergrote, doorschijnende kopieën tijdens een digitale zoom of zoom-through cut */}
            {cf.trail > 0.05
              ? [1, 2, 3, 4].map((k) => (
                  <AbsoluteFill key={`tr${k}`} style={{ opacity: 0.22 * cf.trail }}>
                    <OffthreadVideo
                      src={staticFile(`p/${sb.video}`)}
                      muted
                      style={{ ...videoStyle, transform: `${videoStyle.transform} scale(${1 + 0.05 * k * cf.trail})` }}
                    />
                  </AbsoluteFill>
                ))
              : null}
          </AbsoluteFill>
        );
      })()}
      {solid ? <AbsoluteFill style={{ background: s.bg }} /> : null}
      {behind.map((b, i) => (
        <Title key={`b${i}`} beat={b} s={s} />
      ))}
      {behind.length ? (
        <AbsoluteFill>
          <OffthreadVideo src={staticFile(`p/${sb.person}`)} transparent muted style={videoStyle} />
        </AbsoluteFill>
      ) : null}
      {now.map((b, i) =>
        b.type === "scene" ? <SceneLayer key={`sc${i}`} beat={b} video={sb.video} person={sb.person} filter={s.filter} /> : null,
      )}
      {now.map((b, i) => (b.type === "cutaway" ? <CutawayLayer key={`ca${i}`} beat={b} style={s} /> : null))}
      {now.map((b, i) => (FX_TYPES.includes(b.type) ? <FxLayer key={`fx${i}`} beat={b as FxBeat} sb={sb} style={s} videoStyle={videoStyle} /> : null))}
      {s.vignette ? (
        <AbsoluteFill
          style={{ background: `radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 45%, rgba(0,0,0,${s.vignette}) 100%)` }}
        />
      ) : null}
      <Grain amount={s.grain} />
      <SeasonLayer cfg={(sb as any).season} />
      {front.map((b, i) => (
        <Title key={`f${i}`} beat={b} s={s} />
      ))}
      {now.map((b, i) => {
        if (b.type === "prompt") return <PromptCard key={`c${i}`} beat={b} style={s} />;
        if (b.type === "follow") return <FollowCard key={`c${i}`} beat={b} style={s} />;
        if (b.type === "comment") return <CommentCard key={`c${i}`} beat={b} style={s} />;
        if (b.type === "images") return <FloatingImages key={`c${i}`} beat={b} />;
        if (b.type === "pop") return <PopText key={`c${i}`} beat={b} style={s} />;
        if (b.type === "emoji") return <EmojiPop key={`c${i}`} beat={b} />;
        if ((b as any).type === "stack") return <StackLabels key={`c${i}`} beat={b} style={s} />;
        if ((b as any).type === "search") return <SearchBar key={`c${i}`} beat={b} />;
        if ((b as any).type === "kinetic") return (
          <React.Fragment key={`c${i}`}>
            <AbsoluteFill style={{ background: `rgba(0,0,0,${0.45 * Math.min(1, (t - b.start) / 0.15)})` }} />
            <KineticWord beat={b} />
          </React.Fragment>
        );
        if ((b as any).type === "counter") return <Counter key={`c${i}`} beat={b} />;
        if ((b as any).type === "pill") return <DarkPill key={`c${i}`} beat={b} />;
        if ((b as any).type === "notes") return <NotesCard key={`c${i}`} beat={b} />;
        if ((b as any).type === "freeze") return <FreezeOverlay key={`c${i}`} beat={b} />;
        if ((b as any).type === "zoomcard") return <ZoomCardTitle key={`c${i}`} beat={b} />;
        if ((b as any).type === "fingercard") return <FingerCard key={`c${i}`} beat={b} />;
        if ((b as any).type === "flyin") return <FlyIn key={`c${i}`} beat={b} />;
        if ((b as any).type === "progress") return <ProgressBar key={`c${i}`} beat={b} />;
        if ((b as any).type === "zigzag") return <ZigzagChart key={`c${i}`} beat={b} />;
        if ((b as any).type === "habitgrid") return <HabitGrid key={`c${i}`} beat={b} />;
        if ((b as any).type === "thought") return <ThoughtBubble key={`c${i}`} beat={b} />;
        if ((b as any).type === "crack") return <GlassCrack key={`c${i}`} beat={b} />;
        if ((b as any).type === "escalate") return <Escalate key={`c${i}`} beat={b} />;
        if ((b as any).type === "allornothing") return <AllOrNothing key={`c${i}`} beat={b} />;
        if ((b as any).type === "continue") return <ContinueScreen key={`c${i}`} beat={b} />;
        if (b.type === "image") return <PhotoPop key={`c${i}`} beat={b} style={s} />;
        if (b.type === "chart") return <ChartCard key={`c${i}`} beat={b} style={s} />;
        if (b.type === "meter") return <MeterGraphic key={`c${i}`} beat={b} style={s} />;
        if (b.type === "persona") return <PersonaLabel key={`c${i}`} beat={b} style={s} />;
        if (b.type === "volgstempel") return <VolgStempel key={`c${i}`} beat={b} />;
        if (b.type === "checklist") return <ChecklistCard key={`c${i}`} beat={b} style={s} />;
        return null;
      })}
      {/* hook staat de hele video; hij wijkt zolang iets anders bovenin of over het hele beeld staat */}
      {now.some((b) => (HOOK_YIELD.includes(b.type) && !(b as any).keepHook) || ((b.type === "pop" || b.type === "meter") && ((b as any).y ?? 1120) < 320))
        ? null
        : now.map((b, i) => {
            if (b.type !== "hook") return null;
            // na de eerste seconden schuift de titel kleiner naar boven ("vastgepind"), zodat er ruimte komt voor effecten
            const pinAt = (b as any).pinAt as number | undefined;
            const q = pinAt !== undefined ? interpolate(t, [pinAt, pinAt + 0.3], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.cubic) }) : 0;
            return (
              <AbsoluteFill key={`h${i}`} style={{ transform: `translateY(${-115 * q}px) scale(${1 - 0.42 * q})`, transformOrigin: "50% 120px" }}>
                <HookTitle beat={b} style={s} />
              </AbsoluteFill>
            );
          })}
      {cap.enabled !== false && !(((cap as any).hide ?? []) as { start: number; end: number }[]).some((h) => t >= h.start && t < h.end) && !now.some((b) => b.type === "follow" || b.type === "chart" || (b.type === "volgstempel" && ((b as any).y ?? 980) > 900)) ? (
        <Captions words={sb.words} style={capStyle} size={cap.size} y={((sb as any).split ?? []).some((c: { start: number; end: number }) => t >= c.start && t < c.end) ? 925 : cap.y} maxChars={cap.maxChars} maxWords={cap.maxWords} highlight={cap.highlight} layout={sb.layout} marker={(cap as any).marker} />
      ) : null}
      {sb.beats
        .flatMap((b) => [
          ...(b.sfx ? (Array.isArray(b.sfx) ? b.sfx : [b.sfx]).map((fx) => ({ fx, start: b.start })) : []),
          // checklist: een geluid per vinkje (alleen vinkjes die tijdens de beat aanspringen)
          // opstapelende labels: zacht klikje per label
          // Spel & Verhaal-effecten (Fun.tsx): eigen geluid per moment
          ...(((bb: any) => {
            const o: { fx: string; start: number }[] = [];
            if (bb.type === "flyin") { o.push({ fx: "whoosh", start: bb.start }); if (bb.mode !== "through") o.push({ fx: "boom", start: bb.start + (bb.fly ?? 0.32) }); }
            if (bb.type === "progress") { if (bb.pauseAt) o.push({ fx: "error", start: bb.pauseAt }); if (bb.resumeAt) o.push({ fx: "ding", start: bb.resumeAt }); }
            if (bb.type === "allornothing") { (bb.flips ?? []).forEach((f: number) => o.push({ fx: "click", start: f })); if (bb.xAt) o.push({ fx: "error", start: bb.xAt }); }
            if (bb.type === "continue") { o.push({ fx: "error", start: bb.start }); o.push({ fx: "arcade", start: bb.pressAt ?? bb.end - 0.45 }); }
            if (bb.type === "escalate") (bb.items ?? []).forEach((it: any, k: number, a: any[]) => o.push({ fx: k === a.length - 1 ? "rumble" : "whoosh", start: it.at }));
            if (bb.type === "habitgrid") { const fa = bb.fillAt ?? bb.start + 0.3, fd = bb.fillDur ?? 2.4, N = bb.days ?? 66; o.push({ fx: "error", start: fa + ((bb.miss ?? 23) + 1) / N * fd }); o.push({ fx: "ding", start: fa + fd }); }
            if (bb.type === "zigzag") { const ra = bb.realAt ?? bb.start + 0.8, rd = bb.realDur ?? 2.2, np = (bb.points ?? new Array(12)).length - 1; (bb.dips ?? []).forEach((d: any) => o.push({ fx: "pop", start: d.at ?? ra + rd * (d.i / np) })); }
            if (bb.type === "thought") { o.push({ fx: "pop", start: bb.start }); if (bb.crackAt) o.push({ fx: "crack", start: bb.crackAt }); }
            return o;
          })(b as any)),
          ...((b as any).type === "stack" ? ((b as any).items ?? []).filter((it: any) => it.at > b.start + 0.05).map((it: any) => ({ fx: "click", start: it.at })) : []),
          ...(b.type === "checklist" && b.itemSfx !== "none"
            ? b.items.filter((it) => it.at > b.start + 0.05).map((it) => ({ fx: (b.itemSfx ?? "ding") as string, start: it.at }))
            : []),
        ])
        // losse geluiden op een actie van Wes (bv. gordel-klik), los van een beat: "sfx": [{"fx": "click", "at": 1.5}]
        .concat((((sb as any).sfx ?? []) as { fx: string; at: number }[]).map((x) => ({ fx: x.fx, start: x.at })))
        .map(({ fx, start }, i) => (
          // whoosh iets vóór de beweging; riser piekt precies op het moment zelf
          <Sequence
            key={`s${i}`}
            from={Math.max(0, Math.round((start - (SFX_LEAD[fx] ?? 0)) * fps))}
            durationInFrames={45}
            layout="none"
          >
            <Audio src={staticFile(`sfx/${fx}.wav`)} volume={(SFX_VOL[fx] ?? SFX_DEFAULT) * (sb.sfxVolume ?? 1) * (sb.words?.some((w) => w.s <= start + 0.12 && w.e >= start - 0.05) ? 0.62 : 1)} />
          </Sequence>
        ))}
    </AbsoluteFill>
    </FxLookCtx.Provider>
  );
};
