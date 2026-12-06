"""CC0 geometric studies, independently redrawn after static source review.

The exact study and source-id contracts below describe mechanisms rather than
copying upstream drawing functions, artwork, recipes, or typography.
"""
import math
import re
from .takayu_scene import Scene as _Scene, C, W, D, B, clamp, progress, ease_out, ease_in_out


class Scene(_Scene):
    """Compile sampled transforms to actual SVG transform animations.

    An SVG animate element cannot animate a compound transform string. Each
    transform is instead owned by a separate nested group and animateTransform.
    """
    def move(self,node,values,kind='translate',times=None,**kwargs):
        static=node.get('transform')
        prior=any(child.tag=='animateTransform' and child.get('attributeName')=='transform' for child in node)
        if static or prior:
            # A matching absolute first keyframe owns the original transform.
            # Otherwise keep placement and each animated transform on their own
            # groups, so scale cannot overwrite travel or a glyph's anchor.
            match=re.fullmatch(r'(translate|scale|rotate|skewX|skewY)\(([^()]*)\)',static or '')
            numbers=lambda value:[float(x) for x in re.findall(r'-?\d*\.?\d+(?:e[+-]?\d+)?',str(value))]
            same=match and match[1]==kind and numbers(match[2])==numbers(values[0])
            if static and not prior and same:
                node.attrib.pop('transform')
            elif node.tag=='g':
                content=[child for child in node if child.tag not in{'animate','animateTransform'}]
                target=self.group(node)
                for child in content:node.remove(child);target.append(child)
                node=target
        return super().move(node,values,kind,times,**kwargs)

    def sample(self,node,attribute,function,count=49,**kwargs):
        if attribute!='transform':
            return super().sample(node,attribute,function,count,**kwargs)
        values=[function(i/(count-1))for i in range(count)]
        parts=[re.findall(r'(translate|scale|rotate|skewX|skewY)\(([^()]*)\)',value)for value in values]
        if not parts[0]or any([p[0]for p in part]!=[p[0]for p in parts[0]]for part in parts):
            raise ValueError('Inconsistent sampled transform contract')
        if node.get('transform'):
            raise ValueError('Use an untransformed animation wrapper around a placed glyph')
        content=[child for child in node if child.tag not in{'animate','animateTransform'}]
        current=node
        for i,(kind,_)in enumerate(parts[0]):
            if i:
                current=self.group(current)
            self.move(current,[part[i][1]for part in parts],kind=kind,times=[j/(count-1)for j in range(count)],**kwargs)
        if current is not node:
            for child in content:node.remove(child);current.append(child)
        return list(current)[-1]

# Exact keys are populated below; selection never uses substring matching.
STUDY_KEYS = ('game-impact-fx-armor-crack', 'game-impact-fx-camera-kick', 'game-impact-fx-combo-heat', 'game-impact-fx-critical-compress', 'game-impact-fx-edge-damage', 'game-impact-fx-freeze-color-drain', 'game-impact-fx-loot-beam', 'game-impact-fx-shockwave-type', 'game-impact-fx-slash-reveal', 'game-impact-fx-speedline-tunnel', 'game-outcome-title', 'game-progress-battle-pass', 'game-progress-collection-complete', 'game-progress-energy-refill', 'game-progress-rank-up', 'game-progress-xp-overflow', 'game-reward-daily-bonus', 'game-reward-gacha-pull', 'game-reward-loot-rarity', 'game-reward-reward-card', 'gaze-led-body-turn', 'glitch-in', 'glow-attack-decay', 'glow-pulse', 'glyph-colour-fill', 'gravity-and-squash', 'gravity-scene-drop', 'grid-center', 'grid-row-sweep', 'grid-shuffle', 'grid-spiral', 'grid-wave', 'growing-shaped-aperture', 'gyroscope', 'handdrawn-word-annotation', 'handwritten-static-film-caption', 'hard-cut-caption-page', 'hard-cut-title-cards', 'hierarchical-motion', 'highlight-sweep', 'hinged-letter-turn', 'hinged-surface-reveal', 'holographic-sheen', 'horizontal-scroll-glyph-drop', 'horizontal-scrub', 'hover-lift', 'hover-word-lift', 'icon-morph', 'icon-state-change', 'imagery-inside-glyphs', 'ime-composition-conversion', 'impact-slam-caption', 'impact-typography', 'independent-glyph-jitter', 'indeterminate-travelling-bar', 'ink-reveal', 'inline-validation', 'instant-scene-replacement', 'inward-spiral-text', 'japanese-subtitle-budget', 'jelly-emphasis', 'joint-delayed-follow-through', 'jump-preparation-flight-contact', 'justified-word-stack', 'keyword-scale-emphasis', 'kinetic-type-character-magnetize', 'kinetic-type-counterweight-headline', 'kinetic-type-focus-word-explosion', 'kinetic-type-headline-ribbon', 'kinetic-type-letter-collision', 'kinetic-type-line-break-reflow', 'kinetic-type-terminal-decode', 'kinetic-type-type-tunnel', 'kinetic-type-variable-font-pulse', 'label-loading-dots', 'layer-parallax-extrusion', 'lens-flare-sweep', 'letterbox-opening', 'letterform-aperture-dive', 'light-following-progress', 'light-leak-title-burn', 'light-streak-hidden-cut', 'light-trail', 'line-by-line', 'linear-boundary-reveal', 'linear-travel', 'linear-vertical-credit-roll', 'liquid-morph', 'list-alternate', 'list-stagger', 'list-trim-collapse', 'loading-dots', 'long-press-progress', 'low-frequency-camera-drift', 'low-frequency-organic-drift', 'magnetic-button', 'marker-band-draw', 'matched-geometry-cut', 'mirrored-wave-word-columns', 'modal-surface-arrival', 'momentum-drift', 'mosaic-flip', 'motion-linked-directional-blur', 'moving-magnification-window', 'moving-print-registration', 'moving-reading-focus', 'moving-striped-shadow', 'nearest-neighbor-resolution-change', 'neon-flicker', 'noise-erosion', 'noise-radius-contour', 'noise-reveal', 'nudge', 'numeric-countup', 'numeric-reel-update', 'offset-sparkle-field', 'opposed-layer-motion', 'opposed-text-slices', 'opposing-warning-bands', 'optimistic-update', 'orbit', 'orbital-viewpoint', 'ordered-banner', 'ordered-handwriting', 'ordered-stroke-writing', 'outline-then-fill', 'outside-stack-reorder', 'outward-circle-reveal', 'overexposed-light-cover', 'overlapping-response', 'page-transition-stack', 'page-wipe', 'paint-stroke-cover', 'parallax-layers', 'particle-burst', 'particle-celebration', 'particle-shape-assembly', 'password-strength', 'per-glyph-scale-vanish', 'per-unit-masked-entry', 'perceptual-scale-speed', 'persistent-corner-program-labels', 'perspective-card-carousel', 'perspective-card-exchange', 'perspective-layer-separation', 'perspective-text-crawl', 'perspective-with-shadow', 'phase-aligned-repeat', 'phase-coordinated-walk', 'phrase-aware-reading-layout', 'piecewise-energy-arc', 'pinch-zoom', 'pinned-headline-to-logo', 'pixel-dissolve', 'pixel-row-text-static', 'plate-led-caption-wipe', 'pointer-bulge-lens', 'pointer-controlled-text-wipe', 'pointer-font-weight-falloff', 'pointer-glyph-force', 'pointer-lit-outline', 'pointer-repelled-glyph-particles', 'pointer-resize-box', 'pointer-tilt', 'pop-scale', 'pose-planning', 'position-easing-curves', 'printed-step-pop', 'progress-completion', 'projected-solid-rotation', 'pull-to-refresh', 'pushed-scene-travel', 'radial-actions', 'radial-copy-choreography', 'radial-impact-strokes', 'random-cell-dissolve')
PRIMARY_IDS = {'game-impact-fx-armor-crack': 'catalog-game-impact-fx-armor-crack', 'game-impact-fx-camera-kick': 'catalog-game-impact-fx-camera-kick', 'game-impact-fx-combo-heat': 'catalog-game-impact-fx-combo-heat', 'game-impact-fx-critical-compress': 'catalog-game-impact-fx-critical-compress', 'game-impact-fx-edge-damage': 'catalog-game-impact-fx-edge-damage', 'game-impact-fx-freeze-color-drain': 'catalog-game-impact-fx-freeze-color-drain', 'game-impact-fx-loot-beam': 'catalog-game-impact-fx-loot-beam', 'game-impact-fx-shockwave-type': 'catalog-game-impact-fx-shockwave-type', 'game-impact-fx-slash-reveal': 'catalog-game-impact-fx-slash-reveal', 'game-impact-fx-speedline-tunnel': 'catalog-game-impact-fx-speedline-tunnel', 'game-outcome-title': 'catalog-game-cinematic-defeat-dissolve', 'game-progress-battle-pass': 'catalog-game-progress-battle-pass', 'game-progress-collection-complete': 'catalog-game-progress-collection-complete', 'game-progress-energy-refill': 'catalog-game-progress-energy-refill', 'game-progress-rank-up': 'catalog-game-progress-rank-up', 'game-progress-xp-overflow': 'catalog-game-progress-xp-overflow', 'game-reward-daily-bonus': 'catalog-game-reward-daily-bonus', 'game-reward-gacha-pull': 'catalog-game-reward-gacha-pull', 'game-reward-loot-rarity': 'catalog-game-reward-loot-rarity', 'game-reward-reward-card': 'catalog-game-reward-reward-card', 'gaze-led-body-turn': 'ch-turn', 'glitch-in': 'glitch-in', 'glow-attack-decay': 'tx-glow-pulse', 'glow-pulse': 'glow-pulse', 'glyph-colour-fill': 'tx-color-band-sweep', 'gravity-and-squash': 'tx-drop-bounce-in', 'gravity-scene-drop': 'tr-drop', 'grid-center': 'grid-center', 'grid-row-sweep': 'grid-row-sweep', 'grid-shuffle': 'grid-shuffle', 'grid-spiral': 'grid-spiral', 'grid-wave': 'grid-diagonal', 'growing-shaped-aperture': 'tx-iris-reveal', 'gyroscope': 'gyroscope', 'handdrawn-word-annotation': 'tx-scribble-circle', 'handwritten-static-film-caption': 'tx-cinema-handwritten-subtitle', 'hard-cut-caption-page': 'tx-live-caption-block', 'hard-cut-title-cards': 'tx-eva-mincho-card', 'hierarchical-motion': 'layers3', 'highlight-sweep': 'highlight-sweep', 'hinged-letter-turn': 'tx-flip-up-3d', 'hinged-surface-reveal': 'catalog-game-reward-chest-open', 'holographic-sheen': 'holographic-sheen', 'horizontal-scroll-glyph-drop': 'tx-horizontal-letter-drop', 'horizontal-scrub': 'horizontal-scrub', 'hover-lift': 'hover-lift', 'hover-word-lift': 'tx-hover-word-lift', 'icon-morph': 'icon-morph', 'icon-state-change': 'catalog-ui-button-icon-swap', 'imagery-inside-glyphs': 'tx-texture-fill', 'ime-composition-conversion': 'tx-ime-conversion', 'impact-slam-caption': 'tx-onomatopoeia-impact', 'impact-typography': 'ty-slam', 'independent-glyph-jitter': 'tx-telop-shake', 'indeterminate-travelling-bar': 'ld-bar', 'ink-reveal': 'ink-reveal', 'inline-validation': 'inline-validation', 'instant-scene-replacement': 'tr-cut', 'inward-spiral-text': 'tx-spiral-text', 'japanese-subtitle-budget': 'tx-jp-subtitle-timing', 'jelly-emphasis': 'jelly-emphasis', 'joint-delayed-follow-through': 'ch-tail', 'jump-preparation-flight-contact': 'ch-jump', 'justified-word-stack': 'tx-stacked-justified', 'keyword-scale-emphasis': 'tx-hormozi-caption', 'kinetic-type-character-magnetize': 'catalog-kinetic-type-character-magnetize', 'kinetic-type-counterweight-headline': 'catalog-kinetic-type-counterweight-headline', 'kinetic-type-focus-word-explosion': 'catalog-kinetic-type-focus-word-explosion', 'kinetic-type-headline-ribbon': 'catalog-kinetic-type-headline-ribbon', 'kinetic-type-letter-collision': 'catalog-kinetic-type-letter-collision', 'kinetic-type-line-break-reflow': 'catalog-kinetic-type-line-break-reflow', 'kinetic-type-terminal-decode': 'catalog-kinetic-type-terminal-decode', 'kinetic-type-type-tunnel': 'catalog-kinetic-type-type-tunnel', 'kinetic-type-variable-font-pulse': 'catalog-kinetic-type-variable-font-pulse', 'label-loading-dots': 'tx-loading-dots', 'layer-parallax-extrusion': 'tx-layered-depth', 'lens-flare-sweep': 'lens-flare-sweep', 'letterbox-opening': 'tx-letterbox-reveal', 'letterform-aperture-dive': 'tr-letter', 'light-following-progress': 'catalog-data-story-milestone-firefly', 'light-leak-title-burn': 'tx-light-leak-burn', 'light-streak-hidden-cut': 'tr-streak', 'light-trail': 'cursor-follow', 'line-by-line': 'line-by-line', 'linear-boundary-reveal': 'diagonal-wipe', 'linear-travel': 'linear-travel', 'linear-vertical-credit-roll': 'tx-credits-roll', 'liquid-morph': 'liquid-morph', 'list-alternate': 'list-alternate', 'list-stagger': 'list-cascade', 'list-trim-collapse': 'list-trim-collapse', 'loading-dots': 'loading-dots', 'long-press-progress': 'long-press-progress', 'low-frequency-camera-drift': 'cam-handheld', 'low-frequency-organic-drift': 'lp-wobble', 'magnetic-button': 'magnetic-button', 'marker-band-draw': 'tx-marker-highlight', 'matched-geometry-cut': 'tr-match', 'mirrored-wave-word-columns': 'tx-dual-wave-columns', 'modal-surface-arrival': 'ui-modal', 'momentum-drift': 'momentum-drift', 'mosaic-flip': 'mosaic-flip', 'motion-linked-directional-blur': 'tx-directional-blur-slide', 'moving-magnification-window': 'catalog-ui-material-glass-refraction', 'moving-print-registration': 'lk-riso', 'moving-reading-focus': 'tx-true-focus', 'moving-striped-shadow': 'tx-line-shadow', 'nearest-neighbor-resolution-change': 'lk-pixel', 'neon-flicker': 'neon-flicker', 'noise-erosion': 'tx-noise-dissolve-out', 'noise-radius-contour': 'sh-blob', 'noise-reveal': 'noise-reveal', 'nudge': 'nudge', 'numeric-countup': 'tx-count-up', 'numeric-reel-update': 'catalog-data-story-odometer-cascade', 'offset-sparkle-field': 'pt-twinkle', 'opposed-layer-motion': 'counter', 'opposed-text-slices': 'tx-split-bars-title', 'opposing-warning-bands': 'catalog-game-cinematic-boss-warning', 'optimistic-update': 'optimistic-update', 'orbit': 'orbit', 'orbital-viewpoint': 'cam-orbit', 'ordered-banner': 'catalog-game-cinematic-chapter-intro', 'ordered-handwriting': 'tx-brush-write-on', 'ordered-stroke-writing': 'lk-handwrite', 'outline-then-fill': 'tx-outline-draw', 'outside-stack-reorder': 'catalog-data-story-rank-ladder', 'outward-circle-reveal': 'catalog-ui-button-color-splash', 'overexposed-light-cover': 'tr-leak', 'overlapping-response': 'follow', 'page-transition-stack': 'page-transition-stack', 'page-wipe': 'page-wipe', 'paint-stroke-cover': 'tr-brush', 'parallax-layers': 'parallax-layers', 'particle-burst': 'particle-burst', 'particle-celebration': 'catalog-game-impact-fx-element-burst', 'particle-shape-assembly': 'pt-coalesce', 'password-strength': 'password-strength', 'per-glyph-scale-vanish': 'tx-scale-down-vanish', 'per-unit-masked-entry': 'tx-char-mask-rise', 'perceptual-scale-speed': 'e-expo-scale', 'persistent-corner-program-labels': 'tx-telop-side-super', 'perspective-card-carousel': '3d-coverflow', 'perspective-card-exchange': 'tr-flip', 'perspective-layer-separation': 'catalog-ui-spatial-parallax-inspector', 'perspective-text-crawl': 'tx-opening-crawl', 'perspective-with-shadow': 'solid', 'phase-aligned-repeat': 'lp-seamless', 'phase-coordinated-walk': 'ch-walk', 'phrase-aware-reading-layout': 'tx-bunsetsu-reveal', 'piecewise-energy-arc': 't-energy', 'pinch-zoom': 'pinch-zoom', 'pinned-headline-to-logo': 'tx-sticky-shrink-headline', 'pixel-dissolve': 'pixel-dissolve', 'pixel-row-text-static': 'tx-fuzzy-text', 'plate-led-caption-wipe': 'tx-bar-wipe-reveal', 'pointer-bulge-lens': 'tx-lens-bulge', 'pointer-controlled-text-wipe': 'tx-pointer-reveal-card', 'pointer-font-weight-falloff': 'tx-text-pressure', 'pointer-glyph-force': 'tx-magnetic-letters', 'pointer-lit-outline': 'tx-spotlight-outline', 'pointer-repelled-glyph-particles': 'tx-particle-text', 'pointer-resize-box': 'tx-pointer-highlight-box', 'pointer-tilt': 'pointer-tilt', 'pop-scale': 'badge-pop', 'pose-planning': 'pose', 'position-easing-curves': 'e-apple', 'printed-step-pop': 'tx-comic-pop', 'progress-completion': 'catalog-game-hud-buff-timer', 'projected-solid-rotation': '3d-cube', 'pull-to-refresh': 'pull-to-refresh', 'pushed-scene-travel': 'tr-push', 'radial-actions': 'catalog-ui-control-bubble-expand', 'radial-copy-choreography': 'sh-repeater', 'radial-impact-strokes': 'sh-burst', 'random-cell-dissolve': 'tr-pixel'}

# Exact source membership; unknown study/source combinations are rejected.
BINDINGS = {
    'game-impact-fx-armor-crack': ('catalog-game-impact-fx-armor-crack',),
    'game-impact-fx-camera-kick': ('catalog-game-impact-fx-camera-kick',),
    'game-impact-fx-combo-heat': ('catalog-game-impact-fx-combo-heat',),
    'game-impact-fx-critical-compress': ('catalog-game-impact-fx-critical-compress',),
    'game-impact-fx-edge-damage': ('catalog-game-impact-fx-edge-damage',),
    'game-impact-fx-freeze-color-drain': ('catalog-game-impact-fx-freeze-color-drain',),
    'game-impact-fx-loot-beam': ('catalog-game-impact-fx-loot-beam',),
    'game-impact-fx-shockwave-type': ('catalog-game-impact-fx-shockwave-type',),
    'game-impact-fx-slash-reveal': ('catalog-game-impact-fx-slash-reveal',),
    'game-impact-fx-speedline-tunnel': ('catalog-game-impact-fx-speedline-tunnel',),
    'game-outcome-title': ('catalog-game-cinematic-defeat-dissolve', 'catalog-game-cinematic-victory-title', 'catalog-game-impact-fx-finisher-cut', 'catalog-game-impact-fx-victory-hold'),
    'game-progress-battle-pass': ('catalog-game-progress-battle-pass',),
    'game-progress-collection-complete': ('catalog-game-progress-collection-complete',),
    'game-progress-energy-refill': ('catalog-game-progress-energy-refill',),
    'game-progress-rank-up': ('catalog-game-progress-rank-up',),
    'game-progress-xp-overflow': ('catalog-game-progress-xp-overflow',),
    'game-reward-daily-bonus': ('catalog-game-reward-daily-bonus',),
    'game-reward-gacha-pull': ('catalog-game-reward-gacha-pull',),
    'game-reward-loot-rarity': ('catalog-game-reward-loot-rarity',),
    'game-reward-reward-card': ('catalog-game-reward-reward-card',),
    'gaze-led-body-turn': ('ch-turn',),
    'glitch-in': ('glitch-in',),
    'glow-attack-decay': ('tx-glow-pulse',),
    'glow-pulse': ('glow-pulse',),
    'glyph-colour-fill': ('tx-color-band-sweep', 'tx-karaoke-fill', 'tx-outline-fill-sweep'),
    'gravity-and-squash': ('tx-drop-bounce-in', 'tx-gravity-drop-out', 'tx-raining-characters', 'tx-squash-landing'),
    'gravity-scene-drop': ('tr-drop',),
    'grid-center': ('grid-center',),
    'grid-row-sweep': ('grid-row-sweep',),
    'grid-shuffle': ('grid-shuffle',),
    'grid-spiral': ('grid-spiral',),
    'grid-wave': ('grid-diagonal', 'grid-wave'),
    'growing-shaped-aperture': ('tx-iris-reveal', 'tx-shape-mask-cut'),
    'gyroscope': ('gyroscope',),
    'handdrawn-word-annotation': ('tx-scribble-circle',),
    'handwritten-static-film-caption': ('tx-cinema-handwritten-subtitle',),
    'hard-cut-caption-page': ('tx-live-caption-block', 'tx-pop-on-subtitle'),
    'hard-cut-title-cards': ('tx-eva-mincho-card', 'tx-flash-frame-cut'),
    'hierarchical-motion': ('layers3', 'secondary'),
    'highlight-sweep': ('highlight-sweep', 'light-sweep'),
    'hinged-letter-turn': ('tx-flip-up-3d', 'tx-swing-door', 'tx-y-spin-stagger'),
    'hinged-surface-reveal': ('catalog-game-reward-chest-open', 'catalog-ui-material-paper-fold', 'catalog-ui-spatial-calendar-fold', 'catalog-ui-spatial-layer-peel'),
    'holographic-sheen': ('holographic-sheen',),
    'horizontal-scroll-glyph-drop': ('tx-horizontal-letter-drop',),
    'horizontal-scrub': ('horizontal-scrub',),
    'hover-lift': ('hover-lift', 'lp-float'),
    'hover-word-lift': ('tx-hover-word-lift',),
    'icon-morph': ('icon-morph',),
    'icon-state-change': ('catalog-ui-button-icon-swap', 'catalog-ui-control-lock-unlock', 'catalog-ui-control-mute-pop', 'catalog-ui-control-play-pause'),
    'imagery-inside-glyphs': ('tx-texture-fill',),
    'ime-composition-conversion': ('tx-ime-conversion',),
    'impact-slam-caption': ('tx-onomatopoeia-impact', 'tx-slam-in-title', 'tx-telop-tsukkomi'),
    'impact-typography': ('ty-slam',),
    'independent-glyph-jitter': ('tx-telop-shake', 'tx-wiggly-jitter'),
    'indeterminate-travelling-bar': ('ld-bar',),
    'ink-reveal': ('ink-reveal',),
    'inline-validation': ('inline-validation',),
    'instant-scene-replacement': ('tr-cut',),
    'inward-spiral-text': ('tx-spiral-text',),
    'japanese-subtitle-budget': ('tx-jp-subtitle-timing',),
    'jelly-emphasis': ('jelly-emphasis',),
    'joint-delayed-follow-through': ('ch-tail',),
    'jump-preparation-flight-contact': ('ch-jump',),
    'justified-word-stack': ('tx-stacked-justified',),
    'keyword-scale-emphasis': ('tx-hormozi-caption', 'tx-keyword-punch'),
    'kinetic-type-character-magnetize': ('catalog-kinetic-type-character-magnetize',),
    'kinetic-type-counterweight-headline': ('catalog-kinetic-type-counterweight-headline',),
    'kinetic-type-focus-word-explosion': ('catalog-kinetic-type-focus-word-explosion',),
    'kinetic-type-headline-ribbon': ('catalog-kinetic-type-headline-ribbon',),
    'kinetic-type-letter-collision': ('catalog-kinetic-type-letter-collision',),
    'kinetic-type-line-break-reflow': ('catalog-kinetic-type-line-break-reflow',),
    'kinetic-type-terminal-decode': ('catalog-kinetic-type-terminal-decode',),
    'kinetic-type-type-tunnel': ('catalog-kinetic-type-type-tunnel',),
    'kinetic-type-variable-font-pulse': ('catalog-kinetic-type-variable-font-pulse',),
    'label-loading-dots': ('tx-loading-dots',),
    'layer-parallax-extrusion': ('tx-layered-depth',),
    'lens-flare-sweep': ('lens-flare-sweep',),
    'letterbox-opening': ('tx-letterbox-reveal',),
    'letterform-aperture-dive': ('tr-letter',),
    'light-following-progress': ('catalog-data-story-milestone-firefly', 'catalog-ui-material-viscous-progress'),
    'light-leak-title-burn': ('tx-light-leak-burn',),
    'light-streak-hidden-cut': ('tr-streak',),
    'light-trail': ('cursor-follow', 'light-trail'),
    'line-by-line': ('line-by-line',),
    'linear-boundary-reveal': ('diagonal-wipe', 'image-clip-scrub', 'mask-wipe', 'svg-mask-reveal', 'tr-wipe'),
    'linear-travel': ('linear-travel', 'smooth-arrival'),
    'linear-vertical-credit-roll': ('tx-credits-roll',),
    'liquid-morph': ('liquid-morph',),
    'list-alternate': ('list-alternate',),
    'list-stagger': ('list-cascade', 'list-slide-stack', 'list-stagger'),
    'list-trim-collapse': ('list-trim-collapse',),
    'loading-dots': ('loading-dots',),
    'long-press-progress': ('long-press-progress',),
    'low-frequency-camera-drift': ('cam-handheld',),
    'low-frequency-organic-drift': ('lp-wobble',),
    'magnetic-button': ('magnetic-button',),
    'marker-band-draw': ('tx-marker-highlight',),
    'matched-geometry-cut': ('tr-match',),
    'mirrored-wave-word-columns': ('tx-dual-wave-columns',),
    'modal-surface-arrival': ('ui-modal',),
    'momentum-drift': ('momentum-drift',),
    'mosaic-flip': ('mosaic-flip',),
    'motion-linked-directional-blur': ('tx-directional-blur-slide',),
    'moving-magnification-window': ('catalog-ui-material-glass-refraction', 'catalog-ui-spatial-depth-lens'),
    'moving-print-registration': ('lk-riso',),
    'moving-reading-focus': ('tx-true-focus',),
    'moving-striped-shadow': ('tx-line-shadow',),
    'nearest-neighbor-resolution-change': ('lk-pixel',),
    'neon-flicker': ('neon-flicker', 'tx-neon-flicker'),
    'noise-erosion': ('tx-noise-dissolve-out',),
    'noise-radius-contour': ('sh-blob',),
    'noise-reveal': ('noise-reveal',),
    'nudge': ('nudge',),
    'numeric-countup': ('tx-count-up',),
    'numeric-reel-update': ('catalog-data-story-odometer-cascade', 'catalog-game-hud-score-rollup', 'catalog-kinetic-type-mono-data-shuffle', 'catalog-ui-feedback-number-ticker'),
    'offset-sparkle-field': ('pt-twinkle',),
    'opposed-layer-motion': ('counter',),
    'opposed-text-slices': ('tx-split-bars-title', 'tx-split-halves'),
    'opposing-warning-bands': ('catalog-game-cinematic-boss-warning', 'catalog-game-impact-fx-warning-stripe'),
    'optimistic-update': ('optimistic-update',),
    'orbit': ('orbit',),
    'orbital-viewpoint': ('cam-orbit',),
    'ordered-banner': ('catalog-game-cinematic-chapter-intro', 'catalog-game-progress-quest-banner', 'catalog-game-reward-achievement'),
    'ordered-handwriting': ('tx-brush-write-on', 'tx-handwriting', 'tx-kanji-stroke-order'),
    'ordered-stroke-writing': ('lk-handwrite', 'svg-signature', 'svg-stroke-draw'),
    'outline-then-fill': ('tx-outline-draw',),
    'outside-stack-reorder': ('catalog-data-story-rank-ladder', 'catalog-ui-spatial-depth-stack-reorder'),
    'outward-circle-reveal': ('catalog-ui-button-color-splash', 'catalog-ui-navigation-circular-reveal', 'catalog-ui-spatial-focus-portal'),
    'overexposed-light-cover': ('tr-leak',),
    'overlapping-response': ('follow',),
    'page-transition-stack': ('page-transition-stack',),
    'page-wipe': ('page-wipe',),
    'paint-stroke-cover': ('tr-brush',),
    'parallax-layers': ('parallax-layers',),
    'particle-burst': ('particle-burst', 'radial-flash'),
    'particle-celebration': ('catalog-game-impact-fx-element-burst', 'catalog-game-reward-level-up', 'catalog-ui-button-confetti-burst', 'catalog-ui-control-heart-like', 'catalog-ui-feedback-confetti-rain', 'catalog-ui-feedback-heart-burst'),
    'particle-shape-assembly': ('pt-coalesce',),
    'password-strength': ('password-strength',),
    'per-glyph-scale-vanish': ('tx-scale-down-vanish',),
    'per-unit-masked-entry': ('tx-char-mask-rise', 'tx-line-mask-rise', 'tx-slide-x-mask'),
    'perceptual-scale-speed': ('e-expo-scale',),
    'persistent-corner-program-labels': ('tx-telop-side-super',),
    'perspective-card-carousel': ('3d-coverflow',),
    'perspective-card-exchange': ('tr-flip',),
    'perspective-layer-separation': ('catalog-ui-spatial-parallax-inspector', 'catalog-ui-spatial-spatial-breadcrumb', 'catalog-ui-spatial-volumetric-menu'),
    'perspective-text-crawl': ('tx-opening-crawl',),
    'perspective-with-shadow': ('solid',),
    'phase-aligned-repeat': ('lp-seamless',),
    'phase-coordinated-walk': ('ch-walk',),
    'phrase-aware-reading-layout': ('tx-bunsetsu-reveal', 'tx-phrase-line-break'),
    'piecewise-energy-arc': ('t-energy',),
    'pinch-zoom': ('pinch-zoom',),
    'pinned-headline-to-logo': ('tx-sticky-shrink-headline',),
    'pixel-dissolve': ('pixel-dissolve',),
    'pixel-row-text-static': ('tx-fuzzy-text',),
    'plate-led-caption-wipe': ('tx-bar-wipe-reveal', 'tx-telop-zabuton'),
    'pointer-bulge-lens': ('tx-lens-bulge',),
    'pointer-controlled-text-wipe': ('tx-pointer-reveal-card',),
    'pointer-font-weight-falloff': ('tx-text-pressure', 'tx-variable-proximity'),
    'pointer-glyph-force': ('tx-magnetic-letters', 'tx-proximity-repel'),
    'pointer-lit-outline': ('tx-spotlight-outline',),
    'pointer-repelled-glyph-particles': ('tx-particle-text',),
    'pointer-resize-box': ('tx-pointer-highlight-box',),
    'pointer-tilt': ('pointer-tilt',),
    'pop-scale': ('badge-pop', 'center-punch', 'pop-scale'),
    'pose-planning': ('pose',),
    'position-easing-curves': ('e-apple', 'e-circ', 'e-glide', 'e-house', 'e-inexpo', 'e-inout', 'e-linear', 'e-md3', 'e-md3a', 'e-md3e', 'e-outexpo', 'e-quint', 'e-sine', 'e-whip', 'slowinout'),
    'printed-step-pop': ('tx-comic-pop', 'tx-stamp-cutout'),
    'progress-completion': ('catalog-game-hud-buff-timer', 'catalog-game-hud-cooldown-ability', 'catalog-game-impact-fx-shield-recharge', 'catalog-ui-loading-progress-success'),
    'projected-solid-rotation': ('3d-cube',),
    'pull-to-refresh': ('pull-to-refresh',),
    'pushed-scene-travel': ('tr-push',),
    'radial-actions': ('catalog-ui-control-bubble-expand', 'catalog-ui-spatial-orbit-context', 'catalog-ui-spatial-radial-command-bloom'),
    'radial-copy-choreography': ('sh-repeater',),
    'radial-impact-strokes': ('sh-burst',),
    'random-cell-dissolve': ('tr-pixel',),
}

TIMES = [0, .12, .38, .53, .73, .88, 1]


def _show(s, node, start=.15, end=.8):
    s.anim(node, 'opacity', [0, 0, 1, 1, 0, 0], [0, start, min(start+.04,end), end, min(end+.05,1), 1])


def _word(s, value='MOVE', x=104, y=84, scale=1, parent=None, color=W):
    # Keep placement separate from animated motion. SVG animateTransform replaces
    # a node's transform, so translating the glyph anchor itself loses x/y.
    motion=s.group(parent)
    _,letters=s.word(value,x,y,scale,parent=motion,color=color)
    return motion,letters


def _bezier(x1,y1,x2,y2):
    def fn(x):
        lo=0.;hi=1.
        for _ in range(32):
            t=(lo+hi)/2;u=1-t;xx=3*u*u*t*x1+3*u*t*t*x2+t*t*t
            if xx<x:lo=t
            else:hi=t
        t=(lo+hi)/2;u=1-t
        return 3*u*u*t*y1+3*u*t*t*y2+t*t*t
    return fn


def _panel(s, x=44,y=40,w=232,h=116,label='A',parent=None,color=D):
    g=s.group(parent);s.rect(x,y,w,h,color,g,stroke=C,stroke_width=1.5)
    s.circle(x+w*.22,y+h*.37,12,C,g)
    for i,ww in enumerate((w*.35,w*.57,w*.45)):
        s.rect(x+16,y+h*.62+i*11,ww,4,W,g,rx=2)
    if label:_word(s,label,x+w*.69,y+h*.24,.65,g)
    return g


def _scene_pair(s):
    cid,_=s.clip(x=34,y=28,width=252,height=140)
    v=s.group(clip_path=f'url(#{cid})')
    a=_panel(s,34,28,252,140,'A',v,D)
    b=_panel(s,34,28,252,140,'B',v,'#113f4b')
    return v,a,b


def _cursor(s, xs=(42,155,264),ys=(145,99,146)):
    g=s.group();s.pointer(0,0,g)
    vals=[f'{xs[0]} {ys[0]}',f'{xs[0]} {ys[0]}',f'{xs[1]} {ys[1]}',f'{xs[2]} {ys[2]}',f'{xs[2]} {ys[2]}',f'{xs[0]} {ys[0]}']
    s.move(g,vals,times=[0,.1,.4,.7,.8,1]);return g


def _star(s,x,y,r=16,parent=None,color=C,n=5):
    pts=[]
    for i in range(n*2):
        a=-math.pi/2+i*math.pi/n;rr=r if i%2==0 else r*.43
        pts.append(f'{x+math.cos(a)*rr:.3f},{y+math.sin(a)*rr:.3f}')
    return s.polygon(' '.join(pts),color,parent)


def _check(s,x,y,parent=None):
    return s.path(f'M{x} {y+6}L{x+6} {y+12}L{x+18} {y-3}',W,2.5,parent)


def _ring(s,cx=160,cy=96,r=45,drain=False,parent=None):
    s.circle(cx,cy,r,'none',parent,stroke=D,stroke_width=6)
    p=s.circle(cx,cy,r,'none',parent,stroke=C,stroke_width=6,
        stroke_dasharray=f'{2*math.pi*r} {2*math.pi*r}',stroke_dashoffset=0 if drain else 2*math.pi*r,
        transform=f'rotate(-90 {cx} {cy})')
    vs=[0,0,2*math.pi*r,2*math.pi*r,0]if drain else[2*math.pi*r,2*math.pi*r,0,0,2*math.pi*r]
    s.anim(p,'stroke-dashoffset',vs,[0,.15,.68,.9,1]);return p


def _discrete_words(s,values,x=91,y=83,scale=1,start=.12,end=.86,parent=None):
    n=len(values)
    for i,value in enumerate(values):
        g,_=_word(s,value,x,y,scale,parent)
        lo=start+(end-start)*i/n;hi=start+(end-start)*(i+1)/n
        s.anim(g,'opacity',[0,0,1,1,0,0],[0,lo,lo+.002,hi,min(hi+.002,1),1],discrete=True)


def _draw_strokes(s,signature=False,brush=False):
    paths=['M72 55L87 133','M58 91L113 85','M137 55V135L119 125','M179 68H237L194 114L245 137']
    if signature:paths=['M48 122Q61 47 87 75L79 126Q99 60 113 93L107 122','M107 122Q137 70 150 113T187 106Q210 78 225 110','M69 145Q154 131 259 141']
    for i,d in enumerate(paths):
        p=s.path(d,C if i%2==0 else W,6 if brush else 3,stroke_dasharray='500 500',stroke_dashoffset=500)
        t0=.07+i*.16;t1=t0+.2
        s.anim(p,'stroke-dashoffset',[500,500,0,0,500],[0,t0,t1,.92,1])
    return 'ordered-original-stroke-writing'


def _masked_word(s,kind='band',source=None):
    if kind in {'circle','star','diagonal','rect','inset','cover','brush','glyph'}:
        _,a,b=_scene_pair(s)
        if kind=='cover':
            s.anim(b,'opacity',[0,0,1,1,0],[0,.34,.341,.89,1],discrete=True)
            r=s.rect(34,28,0,140,C)
            s.anim(r,'x',[34,34,34,286,286],[0,.1,.4,.7,1]);s.anim(r,'width',[0,0,252,0,0],[0,.1,.4,.7,1])
            return 'opaque-cover-cut-uncover'
        if kind=='glyph':
            cid,p=s.clip('path',d='M139 69H181V126H139ZM148 78V116H171V78Z',clip_rule='evenodd',fill_rule='evenodd')
            s.move(p,['1 1','1 1','18 18','18 18','1 1'],kind='scale',times=[0,.1,.65,.88,1])
            # Move the mask to the origin before scaling so its center stays fixed.
            p.set('d','M-22 -29H22V29H-22ZM-12 -19V19H12V-19Z')
            # clipPath's own transform maintains a central letter aperture.
            clip=next(x for x in s.defs if x.get('id')==cid);clip.set('transform','translate(160 98)')
        elif kind=='circle':
            cx,cy=(92,122)if source!='catalog-ui-navigation-circular-reveal'else(250,148)
            cid,p=s.clip('circle',cx=cx,cy=cy,r=0);s.anim(p,'r',[0,0,290,290,0],[0,.1,.64,.87,1]);s.circle(cx,cy,3,W)
        elif kind=='star':
            points=[]
            for i in range(10):
                an=-math.pi/2+i*math.pi/5;rr=20 if i%2==0 else 8
                points.append(f'{math.cos(an)*rr:.4f},{math.sin(an)*rr:.4f}')
            cid,p=s.clip('polygon',points=' '.join(points));clip=next(x for x in s.defs if x.get('id')==cid);clip.set('transform','translate(160 98)')
            s.move(p,['0 0','0 0','15 15','15 15','0 0'],kind='scale',times=[0,.12,.65,.88,1])
        elif kind=='diagonal':
            # Reveal the lower-left half-plane across a genuinely slanted edge.
            closed='-1000,-200 -600,-200 -100,300 -1000,300'
            opened='-1000,-200 200,-200 700,300 -1000,300'
            cid,p=s.clip('polygon',points=closed)
            s.anim(p,'points',[closed,closed,opened,opened,closed],[0,.1,.65,.88,1])
        elif kind=='inset':
            cid,p=s.clip(x=141,y=70,width=38,height=56)
            for attr,vals in [('x',[141,141,34,34,141]),('y',[70,70,28,28,70]),('width',[38,38,252,252,38]),('height',[56,56,140,140,56])]:s.anim(p,attr,vals,[0,.1,.65,.88,1])
        elif kind=='brush':
            cid,p=s.clip('path',d='M34 42H35V168H34Z')
            # A compound independent mask, five broad staggered swaths.
            clip=next(x for x in s.defs if x.get('id')==cid);clip.remove(p)
            for i in range(5):
                yy=28+i*28
                a=f'M20 {yy+3}L20 {yy+1}L20 {yy+32}L20 {yy+33}Z'
                end=f'M20 {yy+3}L297 {yy+1}L293 {yy+32}L20 {yy+33}Z'
                q=s.path(a,'none',0,clip,fill=W)
                s.anim(q,'d',[a,a,end,end,a],[0,.08+i*.04,.48+i*.04,.9,1])
        else:
            cid,p=s.clip(x=34,y=28,width=0,height=140);s.anim(p,'width',[0,0,252,252,0],[0,.1,.65,.88,1])
        b.set('clip-path',f'url(#{cid})')
        return 'stationary-scene-'+kind+'-aperture'
    if kind=='ink':
        _,a,b=_scene_pair(s);cid,_=s.clip('circle',cx=160,cy=98,r=0)
        clip=next(x for x in s.defs if x.get('id')==cid);clip.remove(list(clip)[0])
        for i,(x,y,r)in enumerate(((125,78,105),(188,67,108),(168,125,117),(92,117,92))):
            q=s.ellipse(x,y,0,0,W,clip);s.anim(q,'rx',[0,0,r,r,0],[0,.1+i*.035,.62,.9,1]);s.anim(q,'ry',[0,0,r*.8,r*.8,0],[0,.1+i*.035,.62,.9,1])
        b.set('clip-path',f'url(#{cid})');return 'organic-ink-lobe-reveal'
    # Readable glyph path with separate clipped coloration/illumination.
    base,letters=_word(s,'MOTION',59,83,1,color=D)
    top,tletters=_word(s,'MOTION',59,83,1,color=C)
    if kind in {'glow','neon'}:
        for g in tletters:
            for p in g:
                p.set('stroke-width','7');p.set('opacity','.22')
        if kind=='glow':s.anim(top,'opacity',[.08,.9,.2,.08,.08],[0,.2,.35,.7,1])
        else:s.anim(top,'opacity',[0,.1,1,.2,1,.4,1,1,0],[0,.1,.17,.21,.28,.34,.42,.88,1],discrete=True)
        crisp,_=_word(s,'MOTION',59,83,1,color=W);return 'whole-glyph-'+kind+'-envelope'
    if kind=='marker':
        s.body.remove(base);s.body.remove(top)
        r=s.rect(48,99,0,16,C,opacity=.3,rx=1);s.anim(r,'width',[0,0,231,231,0],[0,.15,.6,.9,1]);_word(s,'MOTION',59,83,1)
        return 'marker-band-behind-readable-type'
    if kind=='ellipse':
        s.body.remove(top)
        for p in base.iter():
            if p.get('stroke')==D:p.set('stroke',W)
        d='M47 91C40 43 279 42 279 96S47 151 43 95Q42 64 113 56'
        q=s.path(d,C,3,stroke_dasharray='650 650',stroke_dashoffset=650);s.anim(q,'stroke-dashoffset',[650,650,0,0,650],[0,.12,.58,.9,1]);return 'enclosing-handdrawn-annotation'
    if kind=='spotlight':
        cid,p=s.clip('circle',cx=38,cy=98,r=56);s.anim(p,'cx',[38,38,282,282,38],[0,.15,.75,.9,1]);rim=s.circle(38,98,56,'none',stroke=D,stroke_width=1);s.anim(rim,'cx',[38,38,282,282,38],[0,.15,.75,.9,1])
    else:
        cid,p=s.clip(x=42,y=50,width=0,height=94)
        if kind=='band':
            p.set('width','48');s.anim(p,'x',[-15,-15,290,290,-15],[0,.1,.7,.9,1])
        else:s.anim(p,'width',[0,0,244,244,0],[0,.1,.65,.9,1])
    v=s.group(clip_path=f'url(#{cid})');s.body.remove(top);v.append(top)
    return 'glyph-local-'+kind


def _grid(s,kind,source):
    spiral=[0,1,2,5,8,7,6,3,4]
    for i in range(9):
        col=i%3;row=i//3;x=101+col*42;y=37+row*42
        g=s.group(transform=f'translate({x} {y})');q=s.group(g)
        s.rect(-16,-16,32,32,C,q,rx=3);s.word(str(i+1),-5,-7,.45,parent=q,color=B,width=2)
        if kind=='center':rank=max(abs(col-1),abs(row-1));ox=(1-col)*36;oy=(1-row)*36
        elif kind=='spiral':rank=spiral.index(i);ox=oy=0
        elif kind=='row':rank=row*3+col;ox=-47;oy=0
        elif kind=='scatter':rank=i;ox=((i*31)%81)-40;oy=((i*47)%75)-37
        else:rank=row+col;ox=-22 if source=='grid-diagonal'else 0;oy=22
        a=.08+rank*.022;b=a+.35
        s.anim(q,'opacity',[0,0,1,1,0],[0,a,b,.9,1])
        s.move(q,[f'{ox} {oy}',f'{ox} {oy}','0 0','0 0',f'{ox} {oy}'],times=[0,a,b,.9,1])
        if kind in {'spiral','scatter','center'}:
            content=[child for child in q if child.tag not in{'animate','animateTransform'}];w=s.group(q)
            for child in content:q.remove(child);w.append(child)
            if kind in{'spiral','scatter'}:s.move(w,['-22','-22','0','0','-22'],kind='rotate',times=[0,a,b,.9,1])
            else:s.move(w,['.3 .3','.3 .3','1 1','1 1','.3 .3'],kind='scale',times=[0,a,b,.9,1])
    return 'grid-'+kind+'-arrival-order'


def _list(s,kind,source):
    for i in range(4):
        g=s.group();s.rect(68,36+i*31,184,24,C if i==1 else D,g)
        s.word(str(i+1),78,41+i*31,.45,parent=g)
        for j in range(2):s.rect(110,44+i*31+j*6,100-j*35,2,W,g,rx=0)
        if kind=='collapse':
            if i==1:
                geometry=list(g);g.set('transform','translate(0 67)');motion=s.group(g);inner=s.group(motion,transform='translate(0 -67)')
                for node in geometry:g.remove(node);inner.append(node)
                s.anim(g,'opacity',[1,1,0,0,1],[0,.2,.45,.86,1])
                s.move(motion,['1 1','1 1','1 .01','1 .01','1 1'],kind='scale',times=[0,.2,.45,.86,1])
            elif i>1:s.move(g,['0 0','0 0','0 -31','0 -31','0 0'],times=[0,.23,.55,.86,1])
        else:
            if kind=='alternate':off=f'{-48 if i%2==0 else 48} 0'
            elif source=='list-stagger':off='-40 0'
            elif source=='list-slide-stack':off='0 48'
            else:off='0 -27'
            a=.08+i*.045;b=a+.3
            s.move(g,[off,off,'0 3','0 0','0 0',off],times=[0,a,b,b+.08,.9,1]);s.anim(g,'opacity',[0,0,1,1,0],[0,a,b,.9,1])
    return 'list-'+kind+'-content-state'


def _travel(s,kind):
    s.line(35,132,285,132,D);g=s.group();s.rect(-15,-14,30,28,C,g)
    if kind=='nudge':
        _panel(s,44,32,232,124,'',color=D);s.body.remove(g);s.body.append(g);g.set('transform','translate(106 121)')
        q=s.group(g);s.rect(-36,-14,72,28,C,q);s.move(q,['0 0','0 0','9 0','-3 0','0 0','0 0'],times=[0,.15,.35,.47,.6,1])
    else:
        if kind=='momentum':vals=['49 104','49 104','246 104','261 104','248 104','248 104','49 104']
        elif kind=='smooth':vals=['49 104','49 104','70 104','160 104','270 104','270 104','49 104']
        else:vals=['49 104','49 104','115 104','160 104','270 104','270 104','49 104']
        s.move(g,vals,times=TIMES);s.anim(g,'opacity',[0,1,1,1,1,0,0],TIMES)
    return kind+'-position-response'


def _particles(s,kind):
    if kind=='sparkle':
        for i in range(14):
            x=42+(i*47)%235;y=38+(i*31)%113;g=s.group(transform=f'translate({x} {y})');p=s.group(g)
            s.path('M-7 0H7M0 -7V7',C,2,p)
            s.anim(p,'opacity',[0,1,0,0],begin=(i%5)*.21);s.move(p,['.2 .2','1 1','.2 .2','.2 .2'],kind='scale',begin=(i%5)*.21)
        return 'fixed-location-sparkle-lifetimes'
    for i in range(28):
        angle=i*math.tau/28;dest=(160+math.cos(angle)*110,94+math.sin(angle)*68)
        if kind=='coalesce':
            # An independent closed heart contour; each point keeps its target.
            a=i*math.tau/28;dest=(160+4.4*16*math.sin(a)**3,98-4.4*(13*math.cos(a)-5*math.cos(2*a)-2*math.cos(3*a)-math.cos(4*a)))
            start=(32+(i*73)%257,22+(i*49)%145);vals=[f'{start[0]} {start[1]}']*2+[f'{dest[0]} {dest[1]}']*3+[f'{start[0]} {start[1]}']
        else:
            start=(160,94);vals=['160 94','160 94',f'{dest[0]} {dest[1]}',f'{dest[0]} {dest[1]}','160 94','160 94']
        g=s.group();s.circle(0,0,2+i%3,C if i%4 else W,g);s.move(g,vals,times=[0,.15,.6,.82,.94,1])
        s.anim(g,'opacity',[0,1,1 if kind=='coalesce'else 0,1 if kind=='coalesce'else 0,0,0],[0,.16,.6,.82,.94,1])
    return 'particle-target-assembly'if kind=='coalesce'else'outward-only-particle-burst'


def _contrast_title_word(s,text,x,y,scale,parent,angle=0):
    # Motion Lab's geometric lettering: broad stems, fine cross strokes and
    # short slab terminals suggest high-contrast print without an external font.
    placed=s.group(parent,transform=f'translate({x} {y}) rotate({angle}) scale({scale})')
    _,letters=s.word(text,0,0,1,parent=placed,color=W,width=1.1)
    details={
        'M':('M0 0V28M20 0V28','M-3 0H3M-3 28H3M17 0H23M17 28H23'),
        'O':('M3 1Q0 3 0 9V19Q0 26 3 27M17 1Q20 3 20 9V19Q20 26 17 27',''),
        'V':('M0 0L10 28','M-3 0H4M17 0H23'),
        'E':('M0 0V28','M-3 0H3M-3 28H3'),
        'T':('M10 0V28','M7 28H13'),
        'Y':('M10 14V28','M7 28H13'),
        'P':('M0 0V28','M-3 0H3M-3 28H3'),
        'L':('M0 0V28','M-3 0H3M-3 28H3'),
        'A':('M0 28L10 0','M-3 28H4M17 28H23'),
        'B':('M0 0V28','M-3 0H3M-3 28H3'),
    }
    for char,letter in zip(text,letters):
        stem,serifs=details[char]
        s.path(stem,W,5.2,letter,stroke_linecap='butt',stroke_linejoin='miter')
        if serifs:s.path(serifs,W,1.2,letter,stroke_linecap='butt')
    return placed


def _pen_caption_word(s,text,parent):
    # Independent lowercase pen forms keep their imperfect baseline and slant
    # fixed throughout each page; there is no simulated writing or jitter.
    paths={
        's':'M15 10Q7 3 2 11Q0 16 8 19Q18 23 11 29Q4 33-1 27',
        't':'M8-2Q4 16 5 27Q6 33 13 27M0 10Q7 8 14 9',
        'a':'M14 12Q7 4 2 14Q-3 28 5 29Q12 29 15 15M15 10L12 29Q15 31 18 27',
        'y':'M1 10Q-1 27 6 28Q13 28 16 10Q13 32 7 38Q3 42 0 38',
        'h':'M2-2Q-1 15 0 29M1 18Q10 6 14 15Q17 22 13 29',
        'e':'M1 20Q17 18 14 11Q10 5 3 12Q-3 20 2 27Q8 33 17 26',
        'r':'M1 11L0 29M1 19Q7 7 15 12',
        'm':'M1 11L0 29M1 18Q7 6 10 14L9 28M10 18Q17 7 21 15L20 29',
        'o':'M9 9Q0 8 0 22Q0 32 10 29Q17 27 16 16Q15 9 9 9Z',
        'v':'M0 10Q1 23 6 30Q12 24 17 10',
        'n':'M1 11L0 29M1 18Q11 5 15 15L14 29',
    }
    advance=20;scale=.82
    width=((len(text)-1)*advance+21)*scale
    line=s.group(parent,transform=f'translate({160-width/2:.4f} 116) scale({scale})')
    offsets=(0,.7,-.6,.9,-.3,.5,-.8,.3,-.4)
    for i,char in enumerate(text):
        if char==' ':continue
        glyph=s.group(line,transform=f'translate({i*advance} {offsets[i%len(offsets)]}) rotate({(-2,1,-1,2)[i%4]}) skewX(-7)')
        s.path(paths[char],W,1.9+(i%3)*.18,glyph)
    return line


def _caption(s,kind,source=None):
    if kind=='title' and source=='tx-eva-mincho-card':
        s.rect(0,0,320,178,'#000',rx=0)
        for i in range(3):
            page=s.group()
            if i==0:
                _contrast_title_word(s,'MOVE',47,64,1.85,page)
                _contrast_title_word(s,'LAB',215,139,.48,page)
            elif i==1:
                _contrast_title_word(s,'LAB',47,75,1.6,page)
                _contrast_title_word(s,'TYPE',254,31,1.05,page,90)
                _contrast_title_word(s,'MOVE',50,143,.35,page)
            else:
                _contrast_title_word(s,'MOVE',48,36,.45,page)
                _contrast_title_word(s,'LAB',60,82,2.4,page)
            s.anim(page,'opacity',([1,0,0,0],[0,1,0,0],[0,0,1,1])[i],
                   [0,1/3,2/3,1],discrete=True)
        return 'high-contrast-geometric-serif-large-small-right-angle-title-cuts'
    if kind=='title' and source=='tx-flash-frame-cut':
        s.rect(0,0,320,178,'#000',rx=0)
        for i,(text,scale) in enumerate((('FRAME',1.3),('STORY',1.3),('MOTION',1.08))):
            page=s.group()
            _word(s,text,160-(len(text)*31-11)*scale/2,74,scale,page)
            _word(s,'NEXT',136,130,.4,page,color=C)
            s.anim(page,'opacity',([1,0,0,0],[0,1,0,0],[0,0,1,1])[i],
                   [0,.328,.662,1],discrete=True)
        flash=s.rect(0,0,320,178,'#f5feff',rx=0)
        s.anim(flash,'opacity',[0,1,0,1,0,0],
               [0,.322,.334,.656,.668,1],discrete=True)
        return 'black-title-hard-cuts-hidden-by-two-brief-white-frames'
    if kind in {'hand','budget'} and source in {'tx-cinema-handwritten-subtitle','tx-jp-subtitle-timing'}:
        s.rect(34,26,252,137,D,stroke=C,stroke_width=1.5)
        s.circle(91,66,14,C)
        for i,width in enumerate((121,91,108)):
            s.rect(119,48+i*13,width,4,W,rx=2)
        cid,_=s.clip(x=44,y=108,width=232,height=47)
        subtitles=s.group(clip_path=f'url(#{cid})')
        s.rect(44,108,232,47,B,subtitles,rx=0)
        if kind=='hand':
            for i,text in enumerate(('stay here','move on')):
                page=s.group(subtitles)
                _pen_caption_word(s,text,page)
                s.anim(page,'opacity',[1,1,0,0] if i==0 else [0,0,1,1],
                       [0,.499,.5,1],discrete=True)
            for i in range(15):s.circle(48+(i*47)%226,36+(i*31)%62,.6,W,opacity=.15)
            return 'static-slanted-pen-caption-pages-with-isolated-lower-band'
        cps=4
        _word(s,'4 CPS',137,87,.32,color=C)
        start=.1*s.duration
        for i,text in enumerate(('READ','READMORE')):
            hold=len(text)/cps
            end=start+hold
            lo,hi=start/s.duration,end/s.duration
            page=s.group(subtitles)
            _word(s,text,160-(len(text)*31-11)*.64/2,118,.64,page)
            s.anim(page,'opacity',[0,1,0,0],[0,lo,hi,1],discrete=True)
            s.rect(45+230*lo,168,230*(hi-lo),5,C if i==0 else W,rx=0)
            start=end+.05*s.duration
        playhead=s.line(45,162,45,177,C,1)
        s.move(playhead,['0 0','230 0'])
        return 'four-cps-four-and-eight-character-cues-held-one-and-two-seconds'
    if kind=='cut' and source in {'tx-live-caption-block','tx-pop-on-subtitle'}:
        # Keep the video motif above a dedicated subtitle band. In particular,
        # the placeholder rules must never cross the readable caption glyphs.
        s.rect(34,26,252,137,D,stroke=C,stroke_width=1.5)
        s.circle(91,66,14,C)
        for i,width in enumerate((121,91,108)):
            s.rect(119,48+i*13,width,4,W,rx=2)
        for i,lines in enumerate((('FIRST','PAGE'),('NEXT','BLOCK'))):
            page=s.group()
            s.rect(50,106,220,49,B,page,rx=2)
            for line,text in enumerate(lines):
                x=160-(len(text)*31-11)*.48/2
                _word(s,text,x,112+line*23,.48,page)
            if source=='tx-live-caption-block':
                values=[1,1,0,0] if i==0 else [0,0,1,1]
                s.anim(page,'opacity',values,[0,.499,.5,1],discrete=True)
            else:
                lo,hi=(.13,.43) if i==0 else (.55,.85)
                s.anim(page,'opacity',[0,0,1,1,0,0],
                       [0,lo,lo+.001,hi,hi+.001,1],discrete=True)
        return ('continuous-two-line-subtitle-hard-cuts' if source=='tx-live-caption-block'
                else 'pop-on-two-line-caption-pages-with-empty-holds')
    _panel(s,34,26,252,137,'',color=D)
    if kind in {'cut','budget','hand'}:
        _discrete_words(s,['FIRST','NEXT'],87,116,.7,start=.15,end=.86)
        if kind=='budget':
            s.rect(45,165,80,5,C);s.rect(135,165,130,5,W);p=s.line(45,158,45,177,C,1);s.move(p,['0 0','220 0'])
        elif kind=='hand':
            for i in range(15):s.circle(48+(i*47)%226,40+(i*31)%100,.6,W,opacity=.15)
        return 'whole-caption-'+kind+'-pages'
    if kind=='corner':
        _word(s,'LAB',44,37,.4);cid,_=s.clip(x=186,y=34,width=91,height=28);g=s.group(clip_path=f'url(#{cid})')
        _discrete_words(s,['FIRST','NEXT'],190,39,.45,parent=g)
        return 'anchored-program-and-changing-corner-label'
    _discrete_words(s,['MOVE','TYPE','LAB'],88,82,1,start=.1,end=.9)
    return 'hard-cut-title-card-compositions'


def _type_motion(s,kind,source):
    if kind=='mask-y' and source=='tx-line-mask-rise':
        # Each whole line owns a fixed aperture; glyphs in that line rise as
        # one unit rather than inheriting the per-character mask choreography.
        for i,text in enumerate(('MOTION','DESIGN')):
            y=58+i*52
            cid,_=s.clip(x=55,y=y-4,width=210,height=35)
            window=s.group(clip_path=f'url(#{cid})')
            line=s.group(window)
            s.word(text,77,y,.87,parent=line)
            start=.1+i*.12
            s.move(line,['0 43','0 43','0 0','0 0','0 43'],
                   times=[0,start,.39+i*.12,.88,1])
        return 'two-whole-lines-staggered-rise-through-fixed-apertures'
    if kind=='spiral':
        for i,ch in enumerate('MOTIONLABMOVE'):
            g=s.group();local=s.group(g);s.word(ch,-7,-11,.65,parent=local)
            def pos(t,j=i):
                u=(t+j/14)%1;r=83*(1-u);a=u*math.tau*2.4+j*.28
                return f'{160+r*math.cos(a):.3f} {99+r*math.sin(a):.3f}'
            s.sample(g,'transform',lambda t:'translate('+pos(t)+')',count=49)
            list(g)[-1].tag='animateTransform';list(g)[-1].set('type','translate')
            inner=local
            s.sample(inner,'opacity',lambda t,j=i:clamp((1-(t+j/14)%1)*4))
            # Glyphs shrink with the radius and orient tangent to the spiral.
            s.sample(inner,'transform',lambda t,j=i:f'rotate({((t+j/14)%1)*864+j*16+90:.4f}) scale({max(.04,1-(t+j/14)%1):.4f})')
        return 'inward-spiral-glyph-flow'
    if kind=='slambig' and source=='tx-telop-tsukkomi':
        anchor=s.group(transform='translate(160 98)')
        shake=s.group(anchor)
        slant=s.group(shake,transform='rotate(-12)')
        slam=s.group(slant)
        s.polygon('-98,-31 -78,-31 -69,-43 -56,-31 96,-31 91,28 12,28 1,40 -13,28 -101,28',
                  B,slam,stroke=C,stroke_width=2)
        s.word('WHY?!',-68.4,-14,.95,parent=slam,color=W,width=4.8)
        s.move(slam,['2.6 2.6','2.6 2.6','1 1','1 1','1 1'],kind='scale',
               times=[0,.15,.26,.86,1])
        _show(s,slam,.15,.86)
        s.move(shake,['0 0','0 0','-6 4','5 -4','-2 2','0 0','0 0'],
               times=[0,.25,.28,.31,.35,.42,1])
        for i in range(10):
            a=i*math.tau/10
            ray=s.line(160+math.cos(a)*111,98+math.sin(a)*45,
                       160+math.cos(a)*137,98+math.sin(a)*64,C,2)
            s.anim(ray,'opacity',[0,0,.95,0,0],[0,.25,.27,.36,1])
        return 'slanted-reaction-caption-slam-and-brief-impact-rays'
    if kind in {'slambig','impact'}:
        pivot=s.group(transform='translate(160 98)');g=s.group(pivot);s.word('BOOM',-58,-15,1,parent=g)
        s.move(g,['3 3','3 3','1 1','1 1','1 1'],kind='scale',times=[0,.15,.26,.86,1]);_show(s,g,.15,.86)
        s.move(pivot,['160 98','160 98','154 102','165 94','158 100','160 98','160 98'],times=[0,.25,.28,.31,.35,.42,1])
        for i in range(12):
            a=i*math.tau/12;p=s.line(160+math.cos(a)*70,98+math.sin(a)*43,160+math.cos(a)*95,98+math.sin(a)*64,C,2)
            s.anim(p,'opacity',[0,0,.8,0,0],[0,.26,.28,.43,1])
        return 'whole-word-scale-impact-and-shake'
    if kind=='counterweight':
        s.polygon('160,121 144,151 176,151',D,stroke=W,stroke_width=2)
        pivot=s.group(transform='translate(160 121)');beam=s.group(pivot);s.line(-112,0,112,0,W,5,beam)
        _word(s,'MORE',-115,-46,.65,beam);_word(s,'LESS',28,-46,.65,beam)
        s.move(beam,['15','15','-9','5','-2','0','15'],kind='rotate',times=TIMES)
        return 'damped-counterweight-word-balance'
    if kind=='ribbon':
        g=s.group();p=s.rect(160,78,0,46,C,g);s.anim(p,'x',[160,160,55,55,160],[0,.1,.4,.86,1]);s.anim(p,'width',[0,0,210,210,0],[0,.1,.4,.86,1])
        for sign in(-1,1):
            tail=s.polygon('0,0 37,0 26,18 37,36 0,36',D)
            tail.set('transform',f'translate({40 if sign<0 else 243} 94)');_show(s,tail,.38,.84)
        w,_=_word(s,'MOTION',79,88,.7,color=B);_show(s,w,.29,.85)
        return 'center-grown-band-then-ribbon-tails'
    if kind=='collision':
        a,_=_word(s,'A',50,99,1.5);b,_=_word(s,'B',180,99,1.5)
        s.line(36,145,291,145,D)
        s.move(a,['0 0','0 0','95 0','91 0','91 0','91 0','0 0'],times=[0,.12,.4,.47,.74,.9,1])
        s.move(b,['0 0','0 0','0 0','7 0','76 0','76 0','0 0'],times=[0,.12,.4,.43,.63,.9,1])
        return 'horizontal-glyph-contact-transfer'
    if kind=='justify' and source=='tx-stacked-justified':
        s.rect(38,35,244,121,'none',stroke=D,stroke_width=1.5)
        for i,text in enumerate(('DREAM','BIG','NOW')):
            # Horizontal justification must not increase a short word's height.
            # Each fixed row also clips its entrance before it reaches a neighbor.
            y=47+i*36
            cid,_=s.clip(x=67,y=43+i*36,width=186,height=35)
            window=s.group(clip_path=f'url(#{cid})')
            row=s.group(window)
            fitted=s.group(row,transform=f'translate(72 {y}) scale({176/(len(text)*31-11):.6f} .95)')
            s.word(text,0,0,1,parent=fitted)
            s.move(row,['0 25','0 25','0 0','0 0','0 25'],
                   times=[0,.08+i*.09,.32+i*.09,.9,1])
            _show(s,row,.08+i*.09,.9)
        return 'equal-width-three-row-word-stack-in-fixed-apertures'
    if kind in {'wrap','justify','phrase','phraselayout'}:
        frame=s.rect(38,35,244,121,'none',stroke=D,stroke_width=1.5)
        if kind=='wrap':
            s.anim(frame,'width',[244,244,157,157,244],[0,.12,.45,.72,1]);values=['MAKE','IT','MOVE'];xs=[52,140,190];ys=[66]*3
        elif kind=='justify':values=['DREAM','BIG','NOW'];xs=[72,72,72];ys=[46,82,124]
        else:values=['ONE','SMALL','STEP'];xs=[58,126,95]if kind=='phrase'else[50,150,105];ys=[65,65,107]
        for i,word in enumerate(values):
            if kind=='justify':scale=176/(len(word)*31-11)
            else:scale=.68
            g,_=_word(s,word,xs[i],ys[i],scale)
            if kind=='wrap'and i==2:s.move(g,['0 0','0 0','-137 43','-137 43','0 0'],times=[0,.24,.53,.76,1])
            elif kind=='justify':s.move(g,['0 25','0 25','0 0','0 0','0 25'],times=[0,.08+i*.09,.32+i*.09,.9,1]);_show(s,g,.08+i*.09,.9)
            elif kind=='phrase':s.move(g,['0 12','0 12','0 0','0 0','0 12'],times=[0,.12+i*.12,.3+i*.12,.9,1]);_show(s,g,.12+i*.12,.9)
            elif kind=='phraselayout':s.move(g,['0 0','0 0',f'{-98 if i==1 else 60 if i==2 else 0} {36 if i==1 else 0}',f'{-98 if i==1 else 60 if i==2 else 0} {36 if i==1 else 0}','0 0'],times=[0,.2,.45,.8,1])
        return 'whole-word-'+kind+'-layout'
    if kind in {'tunnel','crawl','credits'}:
        cid,_=s.clip(x=28,y=27,width=264,height=142);v=s.group(clip_path=f'url(#{cid})')
        if kind=='tunnel':
            for i in range(4):
                pivot=s.group(v,transform='translate(160 98)');g=s.group(pivot);s.word('TYPE',-58,-14,1,parent=g)
                a=i*.13;s.move(g,['.2 .2','4 4'],kind='scale',begin=a,duration=4);s.anim(g,'opacity',[0,.9,0],begin=a,duration=4)
        elif kind=='crawl':
            for i in range(7):
                g=s.group(v);s.word('MOTION',-90,0,.8,parent=g)
                def pos(t,j=i):
                    u=(t+j/7)%1;return 164-139*u
                s.sample(g,'transform',lambda t,j=i:f'translate(160 {pos(t,j):.3f}) scale({.95-.8*((t+j/7)%1):.3f} {(.95-.8*((t+j/7)%1))*.65:.3f})')
                s.sample(g,'opacity',lambda t,j=i:clamp((1-(t+j/7)%1)*3))
        else:
            for rep in range(2):
                g=s.group(v)
                for i,word in enumerate(('DIRECTOR','WRITER','CAMERA')):_word(s,word,75,38+i*51+rep*153,.55,g)
                s.move(g,['0 0','0 -153'],duration=4)
        return 'perspective-word-tunnel'if kind=='tunnel'else'upward-'+kind+'-word-flow'
    if kind in {'horizontal-drop','fall','fallout','rain','squash','vanish','jitter','assemble','explode','hinge-x','hinge-y','spin-y','mask-y','mask-x','blur-slide','slices','rows','weight','magnetic','repel','hover','focus','shadow','striped','pointer-weight','particle-type','decode'}:
        if kind=='particle-type':
            # Dot-built, legible L A B, with local pointer displacement.
            patterns=['1000010000100001000011111','0111010001111111000110001','1111010001111101000111110']
            for n,bits in enumerate(patterns):
                for j,on in enumerate(bits):
                    if on!='1':continue
                    x=63+n*67+(j%5)*10;y=61+(j//5)*12;p=s.circle(x,y,2.7,C)
                    def offset(t,x=x,y=y):
                        px=15+290*math.sin(math.pi*t)**2;py=95;dx=x-px;dy=y-py;d=math.hypot(dx,dy);k=18*max(0,1-d/48)/max(1,d);return dx*k,dy*k
                    s.sample(p,'cx',lambda t,x=x,f=offset:x+f(t)[0]);s.sample(p,'cy',lambda t,y=y,f=offset:y+f(t)[1])
            cursor=s.group();s.pointer(0,0,cursor);s.sample(cursor,'transform',lambda t:f'translate({15+290*math.sin(math.pi*t)**2:.4f} 95)')
            return 'pointer-local-dot-glyph-repulsion'
        if kind=='decode':
            for i,char in enumerate('DECODE'):
                _discrete_words(s,['?','7',char],62+i*33,86,.86,start=.1+i*.05,end=.92)
            return 'left-to-right-locking-symbol-resolution'
        if kind=='slices'or kind=='rows':
            count=6 if kind=='slices'else 14
            for j in range(count):
                cid,_=s.clip(x=47,y=68+j*54/count,width=229,height=54/count+.25);v=s.group(clip_path=f'url(#{cid})');g,_=_word(s,'MOTION',59,81,1,v)
                off=(-260 if j%2==0 else 260)if kind=='slices'else(j%3-1)*6
                if kind=='slices':s.move(g,[f'{off} 0',f'{off} 0','0 0','0 0',f'{off} 0'],times=[0,.08+j*.03,.48+j*.03,.88,1])
                else:s.move(g,[f'{off} 0',f'{-off} 0',f'{off/2} 0',f'{off} 0'],discrete=True)
            return 'same-word-opposed-horizontal-slices'if kind=='slices'else'coherent-word-scan-row-jitter'
        if kind in {'shadow','striped','blur-slide'}:
            if kind=='striped':
                # Filled geometric glyph silhouettes are required in a clip:
                # clipping ignores the stroke of an open monoline font path.
                shapes=['M89 62H100V118H123V129H89Z',
                    'M135 129L151 62H164L181 129H169L164 109H150L146 129ZM153 98H162L158 77Z',
                    'M193 62H213Q237 62 227 92Q242 122 216 129H193ZM205 74V88H214Q223 80 214 74ZM205 101V117H216Q227 109 216 101Z']
                cid,_=s.clip('path',d='M0 0H1V1H0Z');clip=next(x for x in s.defs if x.get('id')==cid);clip.remove(list(clip)[0])
                for d in shapes:s.path(d,'none',0,clip,fill=W,fill_rule='evenodd',clip_rule='evenodd',transform='translate(9 9)')
                v=s.group(clip_path=f'url(#{cid})')
                for j in range(18):
                    q=s.line(15+j*18,144,95+j*18,44,C,4,v);s.move(q,['0 0','18 0'])
                for d in shapes:s.path(d,B,1.4,fill=W,fill_rule='evenodd')
                return 'moving-stripes-inside-offset-glyph-shadow'
            for j in range(5,0,-1):
                g,_=_word(s,'MOTION',59+j*3,81+j*2,color=C);g.set('opacity',str(.08+j*.03))
                if kind=='blur-slide':s.move(g,[f'{-260-j*10} 0',f'{-260-j*10} 0','0 0','0 0','260 0'],times=[0,.1,.42,.83,1]);s.anim(g,'opacity',[0,.2,.2,0,0],[0,.12,.35,.45,1])
                else:s.move(g,['0 0',f'{j*2} {j*2}','0 0'])
            g,_=_word(s,'MOTION',59,81)
            if kind=='blur-slide':s.move(g,['-260 0','-260 0','0 0','0 0','260 0'],times=[0,.1,.42,.83,1])
            return 'velocity-linked-horizontal-word-smear'if kind=='blur-slide'else'front-face-and-parallax-extrusion'
        if kind=='focus' and source=='tx-true-focus':
            identifier=f'ml-{s._ids}-reading-soft'
            soft=s.el('filter',s.defs,id=identifier,x='-35%',y='-100%',
                      width='170%',height='300%',color_interpolation_filters='sRGB')
            s.el('feGaussianBlur',soft,stdDeviation=3)
            times=[0,.24,.34,.56,.66,.86,.96,1]
            active=([1,1,0,0,0,0,1,1],
                    [0,0,1,1,0,0,0,0],
                    [0,0,0,0,1,1,0,0])
            scale=.65;padding=8;half_stroke=4*scale/2
            frames=[]
            for i,(word,x) in enumerate((('TRUE',32),('FOCUS',128),('NOW',245))):
                blurred=s.group(filter=f'url(#{identifier})')
                clear=s.group()
                for layer in (blurred,clear):
                    s.word(word,x,84,scale,parent=layer,color=W,width=4)
                s.anim(blurred,'opacity',[1-v for v in active[i]],times)
                s.anim(clear,'opacity',active[i],times)
                width=(len(word)*31-11)*scale
                frames.append((x-padding-half_stroke,width+2*(padding+half_stroke)))
            first,second,third=frames
            selected=[first,first,second,second,third,third,first,first]
            frame=s.rect(first[0],84-padding-half_stroke,first[1],
                         28*scale+2*(padding+half_stroke),'none',
                         stroke=C,stroke_width=2,rx=0)
            s.anim(frame,'x',[x for x,width in selected],times)
            s.anim(frame,'width',[width for x,width in selected],times)
            return 'static-soft-and-crisp-word-pairs-synchronized-with-fitted-focus-frame'
        if kind=='focus':
            for i,word in enumerate(('TRUE','FOCUS','NOW')):
                g,_=_word(s,word,39+i*91,85,.55);s.anim(g,'opacity',[.25,1,.25,.25],begin=i*.7)
            r=s.rect(30,72,75,37,'none',stroke=C,stroke_width=2);s.anim(r,'x',[30,30,118,212,212,30],[0,.1,.38,.68,.9,1]);return 'word-reading-focus-and-tracking-frame'
        if kind=='hover':
            for i,word in enumerate(('ONE','WORD','LIFTS')):
                g,_=_word(s,word,36+i*95,85,.55);s.move(g,['0 0','0 -8','0 0','0 0'],begin=i*.55)
            _cursor(s,(52,159,255),(116,102,115));return 'pointer-selected-whole-word-lift'
        root,letters=_word(s,'MOTION',59,81)
        if kind=='horizontal-drop':s.move(root,['220 0','220 0','0 0','0 0','220 0'],times=[0,.1,.6,.88,1])
        if kind in {'fall','rain','squash'}:s.line(35,134 if kind=='squash' else 140,285,134 if kind=='squash' else 140,D)
        if kind=='explode':
            s.body.remove(root);pivot=s.group(transform='translate(160 98)');center=s.group(pivot);s.word('FOCUS',-52,-12,.75,parent=center)
            s.move(center,['1 1','1 1','1.8 1.8','1.8 1.8','1 1'],kind='scale',times=[0,.2,.5,.86,1])
            for i,word in enumerate(('IDEA','MOVE','TYPE','FORM')):
                a=i*math.pi/2+math.pi/4;x=160+math.cos(a)*70;y=98+math.sin(a)*39;g,_=_word(s,word,x-22,y,.4)
                s.move(g,['0 0','0 0',f'{math.cos(a)*70} {math.sin(a)*42}',f'{math.cos(a)*70} {math.sin(a)*42}','0 0'],times=[0,.2,.6,.88,1]);s.anim(g,'opacity',[1,1,0,0,1],[0,.2,.6,.88,1])
            return 'central-word-growth-and-outward-satellite-loss'
        for i,g in enumerate(letters):
            start=.09+i*.025
            if kind in {'fall','horizontal-drop'}:s.move(g,['0 -120','0 -120','0 40','0 12','0 40','0 30','0 30'],times=[0,start,.38+i*.02,.48+i*.02,.58+i*.02,.7+i*.02,1])
            elif kind=='fallout':s.sample(g,'transform',lambda t,j=i:f'translate(0 {360*progress(t,.2+j*.03,.85)**2:.3f})');list(g)[-1].tag='animateTransform';list(g)[-1].set('type','translate')
            elif kind=='rain':
                a=.07+((i*5)%7)*.04;s.move(g,['0 -120','0 -120','0 25','0 25','0 160'],times=[0,a,a+.25,.72+i*.02,1]);s.anim(g,'opacity',[0,0,1,1,0],[0,a,a+.04,.82,1])
            elif kind=='squash':
                s.move(g,['0 24','0 24','0 -22','0 24','0 24'],times=[0,start,.4+i*.02,.65+i*.02,1]);s.move(g,['1 1','1.1 .8','.8 1.2','1.25 .7','1 1'],kind='scale',times=[0,.2,.4,.65,1])
            elif kind=='vanish':s.move(g,['1 1','1 1','0 0','0 0','1 1'],kind='scale',times=[0,.2+i*.025,.45+i*.025,.92,1]);s.anim(g,'opacity',[1,1,0,0,1],[0,.2+i*.025,.45+i*.025,.92,1])
            elif kind=='jitter':s.move(g,[f'{((i*7+j*11)%11)-5} {((i*13+j*7)%9)-4}'for j in range(9)],duration=1.1,begin=i*.07)
            elif kind=='assemble':
                off=f'{((i*41)%137)-68} {(-1 if i%2 else 1)*45}';s.move(g,[off,off,'0 0','0 0',off],times=[0,start,.58+i*.02,.88,1])
            elif kind in {'hinge-x','hinge-y','spin-y'}:
                px,py=(0,28)if kind=='hinge-x'else(20,0)if kind=='hinge-y'else(10,14)
                content=list(g);pivot=s.group(g,transform=f'translate({px} {py})');turn=s.group(pivot);ink=s.group(turn,transform=f'translate({-px} {-py})')
                for child in content:g.remove(child);ink.append(child)
                vals=['1 .02','1 .02','1 1','1 1','1 .02']if kind=='hinge-x'else['.02 1','.02 1','1 1','1 1','.02 1']
                if kind=='spin-y':vals=['1 1','1 1','-1 1','1 1','1 1']
                s.move(turn,vals,kind='scale',times=[0,start,.48+i*.02,.82,1])
            elif kind in {'mask-y','mask-x'}:
                cid,_=s.clip(x=-4,y=-5,width=29,height=39);outer=list(list(root)[0])[i];outer.set('clip-path',f'url(#{cid})');v='0 40'if kind=='mask-y'else'30 0'
                s.move(g,[v,v,'0 0','0 0',v],times=[0,start,.5+i*.02,.87,1])
            elif kind in {'weight','pointer-weight'}:
                for p in g:
                    if p.tag=='path':
                        if kind=='pointer-weight':s.sample(p,'stroke-width',lambda t,j=i:1+6*max(0,1-abs(69+j*31-(30+265*math.sin(math.pi*t)**2))/85))
                        else:s.anim(p,'stroke-width',[1,1,7,7,1],[0,.13,.42,.8,1])
                if kind=='weight':s.move(g,['0 0','0 0',f'{3*(1-2*i/5):.4f} 0',f'{3*(1-2*i/5):.4f} 0','0 0'],times=[0,.13,.42,.8,1])
            elif kind in {'magnetic','repel'}:
                sign=1 if kind=='magnetic'else -1
                def force(t,j=i,sign=sign):
                    cx=30+265*math.sin(math.pi*t)**2;cy=95+18*math.sin(t*math.tau);dx=cx-(69+j*31);dy=cy-95;d=math.hypot(dx,dy);k=sign*.35*max(0,1-d/100);return f'translate({dx*k:.4f} {dy*k:.4f})'
                s.sample(g,'transform',force)
        if kind in {'magnetic','repel','pointer-weight'}:
            p=s.group();s.pointer(0,0,p);s.sample(p,'transform',lambda t:f'translate({30+265*math.sin(math.pi*t)**2:.4f} {95+18*math.sin(t*math.tau):.4f})')
        return 'independent-glyph-'+kind
    raise ValueError('Unknown reviewed type mechanism: '+kind)


def _game(s,n,source):
    if n==176:
        s.rect(62,35,196,123,D,stroke=W,stroke_width=2)
        for i in range(7):
            a=i*math.tau/7+.3;x=163+math.cos(a)*75;y=94+math.sin(a)*49
            p=s.path(f'M163 94L{163+(x-163)*.44:.3f} {94+(y-94)*.6:.3f}L{x:.3f} {y:.3f}',C,2.5,stroke_dasharray='180 180',stroke_dashoffset=180)
            s.anim(p,'stroke-dashoffset',[180,180,0,0,180],[0,.18,.38,.9,1])
        p=s.circle(163,94,5,W);s.anim(p,'opacity',[0,0,1,0,0],[0,.17,.2,.35,1]);return 'shared-origin-branching-armor-cracks'
    if n==177:
        world=_panel(s,34,33,252,129,'',color=D)
        s.move(world,['0 0','0 0','3 -9','-1 2','0 0','3 -9','0 0','3 -9','0 0','0 0'],times=[0,.1,.12,.18,.24,.35,.47,.59,.73,1])
        s.path('M145 94H154M166 94H175M160 79V88M160 100V109',W,2)
        s.word('08',234,140,.5);return 'repeated-world-recoil-fixed-aim-hud'
    if n==178:
        s.rect(49,128,222,12,D)
        r=s.rect(49,128,0,12,C);s.anim(r,'width',[0,37,74,111,148,185,222,222,0],[0,.12,.22,.32,.42,.52,.62,.9,1],discrete=True)
        s.anim(r,'fill',[D,C,C,'#77bbc5','#a3d3db',W,W],[0,.12,.32,.42,.52,.62,1],discrete=True)
        _discrete_words(s,['1 HIT','2 HIT','3 HIT','4 HIT','5 HIT','6 HIT'],105,74,.8,start=.12,end=.9)
        return 'event-synchronized-hit-count-and-heat-meter'
    if n==179:
        p=s.group(transform='translate(160 95)');g=_panel(s,-105,-55,210,110,'',p)
        _star(s,0,0,27,g)
        s.move(g,['1 1','1 1','.72 1.12','1.14 .93','1 1','1 1'],kind='scale',times=[0,.13,.24,.34,.55,1]);w,_=s.word('CRITICAL',101,157,.55);_show(s,w,.28,.9)
        return 'scene-compression-rebound-and-held-critical'
    if n==180:
        for i in range(7):
            r=s.rect(23+i*4,25+i*4,274-i*8,141-i*8,'none',stroke=C,stroke_width=4,opacity=.16)
            s.anim(r,'opacity',[0,0,.25,.06,0,0],[0,.15,.2,.34,.8,1])
        s.path('M145 94H154M166 94H175M160 79V88M160 100V109',W,2);s.word('HP 24',36,145,.4)
        return 'peripheral-damage-decay-readable-center'
    if n==181:
        for i in range(3):
            g=s.group();q=s.circle(60+i*90,85+i%2*32,12,C if i!=1 else W,g)
            s.move(g,['-22 0','0 0','22 0','22 0','45 0','-22 0'],times=[0,.18,.33,.73,.9,1])
            s.anim(q,'fill',[C,C,W,W,C,C],[0,.31,.35,.71,.75,1]);s.line(32,145,288,145,D)
        w,_=s.word('PAUSE',117,153,.45);_show(s,w,.35,.72)
        return 'motion-freeze-neutralize-hold-resume'
    if n==182:
        s.line(30,154,290,154,D);g=s.group();_star(s,160,143,12,g)
        s.move(g,['0 -65','0 -65','0 3','0 -9','0 0','0 0'],times=[0,.08,.25,.35,.45,1])
        r=s.rect(151,154,18,0,C,opacity=.35)
        s.anim(r,'y',[154,154,31,31,154],[0,.27,.5,.86,1]);s.anim(r,'height',[0,0,123,123,0],[0,.27,.5,.86,1])
        s.ellipse(160,154,25,5,'none',stroke=C,stroke_width=2)
        return 'ground-anchored-upward-growing-loot-beam'
    if n==183:
        _type_motion(s,'slambig',source)
        for i in range(2):
            r=s.ellipse(160,98,20,13,'none',stroke=C if i==0 else W,stroke_width=4)
            a=.28+i*.04;s.anim(r,'rx',[20,20,145,145,20],[0,a,.7,.9,1]);s.anim(r,'ry',[13,13,88,88,13],[0,a,.7,.9,1]);s.anim(r,'opacity',[0,0,.9,0,0],[0,a,a+.01,.7,1])
        return 'word-impact-before-expanding-shock-rings'
    if n==184:
        _word(s,'SLASH',83,86,1,color=D);cid,p=s.clip('polygon',points='-10,0 -10,0 -10,200 -10,200')
        s.anim(p,'points',['-10,0 -10,0 -10,200 -10,200','-10,0 -10,0 -10,200 -10,200','-10,0 360,0 450,200 -10,200','-10,0 360,0 450,200 -10,200','-10,0 -10,0 -10,200 -10,200'],[0,.15,.55,.88,1])
        g,_=_word(s,'SLASH',83,86);g.set('clip-path',f'url(#{cid})')
        l=s.line(-30,32,30,164,C,3);s.move(l,['-50 0','-50 0','360 0','360 0','-50 0'],times=[0,.15,.55,.9,1]);_show(s,l,.15,.56)
        return 'oblique-slash-synchronized-glyph-wipe'
    if n==185:
        for i in range(25):
            a=i*math.tau/25;x,y=math.cos(a),math.sin(a);p=s.line(160+x*15,98+y*10,160+x*23,98+y*15,C if i%4==0 else D,2)
            for attr,base,axis in [('x1',160,x),('x2',160,x),('y1',98,y*.62),('y2',98,y*.62)]:
                rs=[14,14,130,200,14]if attr.endswith('1')else[20,20,172,245,20]
                s.anim(p,attr,[base+axis*r for r in rs],[0,.1,.6,.88,1],begin=i%5*.12)
            s.anim(p,'opacity',[0,.7,.8,0,0],[0,.15,.6,.88,1],begin=i%5*.12)
        _word(s,'RUSH',114,85,.7);return 'outward-moving-vanishing-point-speed-rays'
    if n==186:
        if source=='catalog-game-impact-fx-finisher-cut':return _type_motion(s,'slices',source)
        if source=='catalog-game-impact-fx-victory-hold':return _type_motion(s,'slambig',source)
        if source=='catalog-game-cinematic-victory-title':
            g,ls=_word(s,'VICTORY',64,84,.85)
            for i,p in enumerate(ls):s.move(p,[f'{(i-3)*18} 0','0 0','0 0'],times=[0,.5,1])
            p=s.line(70,125,250,125,C,2);_show(s,p,.45,.92);return 'victory-tracking-contract-and-hold'
        root,letters=_word(s,'DEFEAT',67,77,1)
        for i,g in enumerate(letters):
            t=.22+i*.04;s.move(g,['0 0','0 0','0 -21','0 -21','0 0'],times=[0,t,t+.25,.94,1]);s.anim(g,'opacity',[1,1,0,0,1],[0,t,t+.25,.94,1])
        w,_=s.word('TRY AGAIN',94,139,.5);_show(s,w,.55,.95);return 'defeat-letter-loss-retained-retry-action'
    if n==187:
        xs=[61,127,193,259];s.line(39,113,282,113,D,4);p=s.line(39,113,127,113,C,4);s.anim(p,'x2',[127,127,193,193,127],[0,.15,.52,.88,1])
        for i,x in enumerate(xs):
            q=s.rect(x-20,57,40,41,C if i<2 else D,stroke=W,stroke_width=1)
            s.circle(x,113,5,C if i<2 else D);s.word(str(i+6),x-5,65,.55,color=B if i<2 else W)
            if i==2:s.anim(q,'fill',[D,D,C,C,D],[0,.51,.54,.9,1],discrete=True)
            elif i<2:_check(s,x-8,86)
        return 'progress-threshold-unlocks-only-reached-tier'
    if n==188:
        for i in range(6):
            x=98+i%3*45;y=39+i//3*48;s.rect(x-17,y-17,34,34,D,stroke=C if i<5 else W,stroke_width=1)
            if i<5:_star(s,x,y,9)
        g=s.group();_star(s,0,0,10,g)
        s.move(g,['282 156','282 156','260 53','188 87','188 87','188 87'],times=[0,.14,.32,.5,.9,1])
        w,_=s.word('100%',108,137,.8);_show(s,w,.54,.92);return 'last-token-fills-only-vacant-collection-slot'
    if n==189:
        s.rect(66,62,180,69,'none',stroke=W,stroke_width=3);s.rect(249,85,8,23,W)
        fill=s.rect(73,69,24,55,C);s.anim(fill,'width',[24,24,166,166,24],[0,.13,.65,.9,1]);s.anim(fill,'opacity',[.4,1,.4,1,1,1],[0,.2,.35,.5,.66,1])
        _discrete_words(s,['15%','45%','80%','FULL'],107,149,.6,start=.1,end=.92);return 'refilling-battery-pulses-then-rests-full'
    if n==190:
        s.polygon('123,42 197,42 197,111 160,141 123,111',D,stroke=C,stroke_width=3)
        _discrete_words(s,['B','A'],147,70,1.2,start=.12,end=.92)
        g=s.group();_star(s,160,95,58,g,color=W,n=6);s.anim(g,'opacity',[0,0,.2,0,0],[0,.4,.44,.65,1])
        w,_=s.word('PROMOTED',95,151,.5);_show(s,w,.5,.9);return 'rank-badge-b-to-a-promotion'
    if n==191:
        s.rect(45,112,230,15,D);p=s.rect(45,112,184,15,C)
        s.anim(p,'width',[184,184,230,0,57.5,57.5,184],[0,.12,.35,.42,.62,.9,1])
        _discrete_words(s,['LV 7','LV 8'],105,65,.9,start=.1,end=.93)
        _discrete_words(s,['80%','100%','25%'],124,143,.5,start=.1,end=.93)
        return 'experience-full-level-advance-remainder-carry'
    if n==192:
        for i in range(7):
            g=s.group();s.rect(26+i*39,78,31,48,D,g,stroke=C if i==6 else W,stroke_width=1)
            if i<6:_check(s,34+i*39,92,g)
            else:
                s.move(g,['0 0','0 0','0 -14','0 -14','0 0','0 0'],times=[0,.15,.35,.65,.83,1]);q=_check(s,34+i*39,92,g);_show(s,q,.48,.95)
        return 'claimed-history-plus-current-day-claim'
    if n==193:
        for sign in(-1,1):
            g=s.group();d='M127 96A33 33 0 0 1 193 96Z'if sign<0 else'M127 96A33 33 0 0 0 193 96Z';s.path(d,C if sign<0 else W,2,g,fill=D)
            s.move(g,['0 0','2 0','-2 0','0 0',f'0 {sign*42}',f'0 {sign*42}','0 0'],times=[0,.12,.2,.28,.48,.88,1]);s.anim(g,'opacity',[1,1,0,0,1],[0,.45,.62,.9,1])
        w,_=s.word('RARE',106,82,1);_show(s,w,.47,.9);return 'vertical-capsule-shell-open-reward-reveal'
    if n==194:
        q=s.rect(117,48,86,86,D,stroke=W,stroke_width=2);s.anim(q,'stroke',[W,W,C,C,W],[0,.35,.42,.9,1],discrete=True)
        _discrete_words(s,['?','!'],149,76,1,start=.1,end=.9);w,_=s.word('RARE',123,150,.55);_show(s,w,.47,.9)
        scan=s.line(118,50,202,50,C,2);s.anim(scan,'y1',[50,50,132,132,50],[0,.1,.36,.9,1]);s.anim(scan,'y2',[50,50,132,132,50],[0,.1,.36,.9,1]);s.anim(scan,'opacity',[1,1,0,0,1],[0,.36,.4,.9,1]);return 'unknown-item-scan-then-rarity-frame'
    if n==195:
        p=s.group(transform='translate(160 90)');g=s.group(p);s.rect(-39,-51,78,102,D,g,stroke=C,stroke_width=3)
        old,_=s.word('?',-10,-14,1,parent=g);new,_=s.word('A',-10,-14,1,parent=g)
        s.move(g,['1 1','1 1','.02 1','1 1','1 1'],kind='scale',times=[0,.18,.42,.65,1]);s.move(p,['160 90','160 90','160 76','160 84','160 84'],times=[0,.13,.35,.7,1])
        s.anim(old,'opacity',[1,1,0,0],[0,.42,.421,1],discrete=True);s.anim(new,'opacity',[0,0,1,1],[0,.42,.421,1],discrete=True)
        w,_=s.word('REWARD',112,152,.55);_show(s,w,.67,.92);return 'lift-card-edge-face-swap-then-name'
    raise ValueError('Unknown reviewed game study')


def _ui(s,kind,source):
    if kind in {'lift','magnetic','tilt','pinch','lens','modal','pull','stack','carousel'}:
        if kind=='lens':
            if source=='catalog-ui-material-glass-refraction':
                for x in range(40,282,22):s.line(x,32,x,166,D,1)
                for y in range(34,167,22):s.line(35,y,285,y,D,1)
                cid,window=s.clip(x=53,y=46,width=88,height=105,rx=4)
                region=s.group(clip_path=f'url(#{cid})')
                for x in range(40,282,22):s.path(f'M{x+10} 32Q{x+25} 99 {x+10} 166',W,1.4,region)
                for y in range(34,167,22):s.path(f'M35 {y+6}Q160 {y-7} 285 {y+6}',C,1.4,region)
                glass=s.rect(53,46,88,105,W,opacity=.08,stroke=C,stroke_width=2,rx=4)
                rim=s.rect(57,50,2,97,W,opacity=.8,rx=0)
                for node,offset in [(window,0),(glass,0),(rim,4)]:
                    s.sample(node,'x',lambda t,offset=offset:53+offset+124*math.sin(math.pi*t)**2)
                return 'rectangular-refracting-sheet-over-grid'
            _panel(s,35,33,250,132,'',color=D)
            cid,p=s.clip('circle',cx=97,cy=100,r=38);v=s.group(clip_path=f'url(#{cid})')
            large=_panel(s,35,33,250,132,'',v,'#173c46')
            # Keep corresponding scene point under the moving lens center.
            s.sample(large,'transform',lambda t:f'translate({-88-110*math.sin(math.pi*t)**2:.3f} -100) scale(2)')
            s.sample(p,'cx',lambda t:88+110*math.sin(math.pi*t)**2)
            rim=s.circle(88,100,38,'none',stroke=C,stroke_width=2);s.sample(rim,'cx',lambda t:88+110*math.sin(math.pi*t)**2)
            return 'moving-lens-corresponding-local-magnification'
        if kind=='modal':
            for i in range(4):s.rect(31+i*66,34,55,125,D)
            dark=s.rect(26,29,268,136,B,opacity=0);s.anim(dark,'opacity',[0,0,.75,.75,0],[0,.12,.4,.85,1])
            pivot=s.group(transform='translate(160 99)');g=_panel(s,-85,-48,170,96,'',pivot,'#143946')
            s.move(g,['0 18','0 18','0 -2','0 0','0 0','0 18'],times=[0,.12,.37,.46,.86,1]);s.move(g,['.94 .94','.94 .94','1 1','1 1','.94 .94'],kind='scale',times=[0,.12,.42,.86,1]);_show(s,g,.12,.86)
            return 'dim-backdrop-spring-modal-arrival'
        if kind=='pull':
            cid,_=s.clip(x=75,y=28,width=170,height=135);v=s.group(clip_path=f'url(#{cid})');content=s.group(v)
            for i in range(5):s.rect(86,38+i*28,148,20,D,content)
            s.move(content,['0 0','0 0','0 39','0 39','0 -3','0 0'],times=[0,.1,.35,.65,.83,1])
            r=s.circle(160,45,9,'none',stroke=C,stroke_width=3,stroke_dasharray='38 20');s.move(r,['0 160 45','360 160 45','720 160 45'],kind='rotate',duration=2);_show(s,r,.32,.69)
            return 'resisted-list-pull-spinner-and-spring-return'
        if kind=='stack':
            cid,_=s.clip(x=37,y=27,width=246,height=139);v=s.group(clip_path=f'url(#{cid})')
            back=_panel(s,37,27,246,139,'A',v);new=_panel(s,37,27,246,139,'B',v,'#143f4a')
            s.move(back,['1 1','.94 .94','.94 .94','1 1'],kind='scale');s.anim(back,'opacity',[1,.45,.45,1])
            s.move(new,['0 160','0 160','0 0','0 0','0 160'],times=[0,.14,.55,.86,1]);return 'incoming-page-rises-over-receding-page'
        if kind=='carousel':
            def selection(t):
                def response(u):
                    u=max(0,u)*7
                    return 1-math.exp(-7*u)*(math.cos(12*u)+7/12*math.sin(12*u))
                return 1+sum(delta*response(t-at) for at,delta in[(.12,1),(.34,1),(.57,-1),(.79,-1)])
            def points(t,index):
                d=index-selection(t);ang=clamp(abs(d))*1.02*(1 if d>=0 else-1)
                x=d*68+18*clamp(abs(d))*(1 if d>=0 else-1);z=64*min(1,abs(d));out=[]
                for u,v in[(-34,-46),(34,-46),(34,46),(-34,46)]:
                    depth=z-u*math.sin(ang);persp=360/(360+depth)
                    out.append(f'{160+(x+u*math.cos(ang))*persp:.3f},{99+v*persp:.3f}')
                return ' '.join(out)
            cid,_=s.clip(x=27,y=28,width=266,height=142);v=s.group(clip_path=f'url(#{cid})')
            for front in(False,True):
                for i in range(5):
                    p=s.polygon(points(0,i),D,v,stroke=W,stroke_width=1.5)
                    s.sample(p,'points',lambda t,j=i:points(t,j),count=49)
                    s.sample(p,'opacity',lambda t,j=i,f=front:(1 if(abs(j-selection(t))<.52)==f else 0)*(1-min(.6,abs(j-selection(t))*.25)),count=49,discrete=True)
                    s.sample(p,'fill',lambda t,j=i:C if round(selection(t))==j else D,count=49,discrete=True)
            return 'horizontal-coverflow-spring-selection-and-foreshortened-sides'
        if kind=='pinch':
            cid,_=s.clip(x=42,y=30,width=236,height=132);v=s.group(clip_path=f'url(#{cid})');pivot=s.group(v,transform='translate(160 98)');g=_panel(s,-62,-40,124,80,'',pivot)
            s.move(g,['1 1','1 1','1.8 1.8','1.8 1.8','1.36 1.36','1.4 1.4'],kind='scale',times=[0,.1,.47,.56,.75,1])
            for sign in(-1,1):
                q=s.circle(160+sign*25,98+sign*15,9,'none',stroke=W,stroke_width=2);s.anim(q,'cx',[160+sign*25,160+sign*25,160+sign*49,160+sign*49],[0,.1,.47,1]);s.anim(q,'cy',[98+sign*15,98+sign*15,98+sign*29,98+sign*29],[0,.1,.47,1]);s.anim(q,'opacity',[1,1,0,0],[0,.48,.59,1])
            return 'two-touch-midpoint-zoom-bounded-release'
        if kind=='tilt':
            shapes=['M86 54L237 54L237 145L86 145Z','M94 64L245 45L245 151L94 139Z','M76 48L224 62L224 139L76 151Z','M86 54L237 54L237 145L86 145Z']
            p=s.path(shapes[0],C,2,fill=D);s.anim(p,'d',shapes)
            cid,c=s.clip('path',d=p.get('d'));s.anim(c,'d',shapes)
            v=s.group(clip_path=f'url(#{cid})');shine=s.ellipse(205,79,43,28,W,v,opacity=.16);s.anim(shine,'cx',[205,105,215,205]);_cursor(s,(55,243,60),(140,74,70))
            return 'pointer-led-rigid-card-tilt-opposed-highlight'
        shadow=s.ellipse(160,146,59,8,B);g=_panel(s,93,54,134,83,'',color=D)
        if kind=='lift':
            s.move(g,['0 0','0 0','0 -12','0 -12','0 0'],times=[0,.15,.35,.72,1]);s.anim(shadow,'rx',[59,59,72,72,59],[0,.15,.35,.72,1]);s.anim(shadow,'opacity',[.8,.8,.35,.35,.8],[0,.15,.35,.72,1])
            if source!='lp-float':_cursor(s,(277,173,280),(160,101,161))
        else:
            s.move(g,['0 0','0 0','10 -8','-9 5','0 0'],times=[0,.13,.4,.67,1]);_cursor(s,(283,213,52),(150,65,146))
        return 'hover-height-and-ground-shadow'if kind=='lift'else'limited-pointer-attraction-and-return'
    if kind=='inline':
        s.rect(58,43,204,36,D,stroke=W,stroke_width=1);s.word('VALUE',76,51,.55)
        cid,p=s.clip(x=58,y=85,width=204,height=0);g=s.group(clip_path=f'url(#{cid})');s.rect(58,85,204,38,'#134550',g);s.word('VALID',94,93,.55,parent=g);_check(s,69,98,g)
        s.anim(p,'height',[0,0,38,38,0],[0,.2,.5,.88,1]);return 'field-dependent-inline-validation-row'
    if kind=='longpress':
        s.circle(160,98,33,D);r=_ring(s,160,98,45);s.anim(r,'stroke-dashoffset',[283,283,170,283,283,0,0,283],[0,.1,.25,.32,.43,.77,.92,1])
        q=_check(s,150,94);_show(s,q,.78,.94);p=s.circle(160,98,25,C,opacity=.12);s.anim(p,'r',[25,23,25,23,25],[0,.15,.33,.5,1]);return 'early-release-reset-then-confirmed-hold-ring'
    if kind=='password':
        s.rect(35,35,174,33,D,stroke=W,stroke_width=1)
        for i in range(11):q=s.circle(49+i*13,51,2.7,W);_show(s,q,.05+i*.035,.93)
        for i in range(4):
            s.rect(35+i*45,83,39,9,D);q=s.rect(35+i*45,83,39,9,C);_show(s,q,.16+i*.16,.93)
            s.rect(224,42+i*27,13,13,D);p=_check(s,226,44+i*27);_show(s,p,.16+i*.16,.93)
        _discrete_words(s,['WEAK','FAIR','GOOD','STRONG'],52,122,.65,start=.16,end=.94);return 'typed-input-strength-segments-rule-confirmation'
    if kind=='optimistic':
        s.rect(61,62,198,62,D);s.rect(78,80,21,21,'none',stroke=W,stroke_width=2)
        q=_check(s,79,82);_show(s,q,.15,.92);s.word('SAVE',122,80,.75)
        r=s.circle(241,92,8,'none',stroke=C,stroke_width=2,stroke_dasharray='30 22');s.move(r,['0 241 92','360 241 92'],kind='rotate',duration=1);_show(s,r,.16,.58)
        p=_check(s,229,85);_show(s,p,.6,.92);return 'immediate-provisional-state-then-confirmation'
    if kind=='icons':
        s.rect(105,54,110,90,D,stroke=C,stroke_width=1.5)
        if source=='catalog-ui-control-play-pause':
            a=s.polygon('143,76 143,122 181,99',W);b=s.group();s.rect(143,77,11,43,W,b,rx=1);s.rect(170,77,11,43,W,b,rx=1)
        elif source=='catalog-ui-control-lock-unlock':
            s.rect(135,91,50,35,C);a=s.path('M143 91V77Q160 58 177 77V91',W,5);b=s.path('M143 91V77Q158 57 175 75',W,5)
        elif source=='catalog-ui-control-mute-pop':
            s.polygon('134,87 146,87 160,75 160,123 146,111 134,111',W);a=s.path('M171 83Q190 99 171 115',C,3);b=s.path('M171 86L191 113M191 86L171 113',C,3)
        else:
            a=s.group();b=s.group()
            for j in range(3):s.line(139,85+j*14,182,85+j*14,W,3,a)
            s.path('M143 82L179 118M179 82L143 118',C,3,b)
        s.anim(a,'opacity',[1,1,0,0,1],[0,.25,.43,.85,1]);s.anim(b,'opacity',[0,0,1,1,0],[0,.25,.43,.85,1]);return 'coherent-control-icon-state-exchange'
    if kind=='radial':
        cx,cy=160,128 if source=='catalog-ui-control-bubble-expand'else 100
        count=5 if source=='catalog-ui-spatial-radial-command-bloom'else 3
        for i in range(count):
            a=(-150+i*60)*math.pi/180 if count==3 else(-90+i*72)*math.pi/180
            x=cx+math.cos(a)*64;y=cy+math.sin(a)*64
            g=s.group();s.circle(0,0,13,C,g);s.path('M-4 0H4M0 -4V4',B,2,g)
            if source=='catalog-ui-spatial-orbit-context':
                s.sample(g,'transform',lambda t,aa=a:f'translate({cx+64*math.cos(aa-1.5*(1-ease_out(progress(t,.12,.55)))):.3f} {cy+64*math.sin(aa-1.5*(1-ease_out(progress(t,.12,.55)))):.3f})')
            else:s.move(g,[f'{cx} {cy}',f'{cx} {cy}',f'{x} {y}',f'{x} {y}',f'{cx} {cy}'],times=[0,.12+i*.025,.47+i*.025,.86,1])
            _show(s,g,.12+i*.025,.86)
        s.circle(cx,cy,20,D,stroke=W,stroke_width=2);s.path(f'M{cx-7} {cy}H{cx+7}M{cx} {cy-7}V{cy+7}',W,2)
        return 'radial-action-budding-held-targets'
    raise ValueError('Unknown reviewed interface mechanism: '+kind)


def _cube(s):
    verts=[(x,y,z)for x in(-1,1)for y in(-1,1)for z in(-1,1)]
    faces=((0,1,3,2),(4,5,7,6),(0,1,5,4),(2,3,7,6),(0,2,6,4),(1,3,7,5))
    # Periodic geometric projection, with explicit face visibility from normals.
    def project(t):
        a=t*math.tau;c=math.cos(a);sn=math.sin(a);out=[]
        for x,y,z in verts:
            xx=(x*c+z*sn)*48;zz=(-x*sn+z*c)*48;yy=y*46;yy,zz=yy*.9-zz*.43,yy*.43+zz*.9;k=320/(320+zz)
            out.append((160+xx*k,99+yy*k,zz))
        return out
    for i,f in enumerate(faces):
        q=s.polygon(' '.join(f'{project(0)[j][0]},{project(0)[j][1]}'for j in f),C if i%2 else D,stroke=W,stroke_width=1.4)
        s.sample(q,'points',lambda t,ff=f:' '.join(f'{project(t)[j][0]:.4f},{project(t)[j][1]:.4f}'for j in ff),count=65)
        def visible(t,ff=f):
            p=project(t);a,b,c=(p[ff[j]]for j in range(3));area=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);return 1 if(area<0)==(i in{0,3,4})else 0
        s.sample(q,'opacity',visible,count=65,discrete=True)
    return 'eight-vertex-rotating-projected-solid'


def _aux(s,n,source):
    if n in {196,237,238,324}:
        s.line(35,157,285,157,D)
        if n==237:
            head=s.group();s.circle(80,122,22,C,head);s.move(head,['0 0','0 0','125 0','125 0','0 0'],times=[0,.12,.4,.65,1])
            for i in range(5):
                p=s.line(80-i*14,123,66-i*14,123,W,max(2,7-i))
                s.sample(p,'x1',lambda t,j=i:80-j*14+125*(ease_in_out(progress(t,.12+j*.025,.4+j*.025))-ease_in_out(progress(t,.66+j*.025,.95+j*.005))))
                s.sample(p,'x2',lambda t,j=i:66-j*14+125*(ease_in_out(progress(t,.145+j*.025,.425+j*.025))-ease_in_out(progress(t,.685+j*.025,.96+j*.005))))
            return 'attached-joints-increasing-delayed-follow-through'
        figure=s.group();body=s.rect(140,90,40,57,C,figure,rx=14);head=s.group(figure);s.circle(160,70,25,W,head)
        eyes=s.group(head)
        for x in(151,168):s.circle(x,66,3,B,eyes)
        if n==196:
            s.move(eyes,['0 0','0 0','11 0','11 0','0 0'],times=[0,.1,.2,.65,1]);s.move(head,['0 0','0 0','8 0','8 0','0 0'],times=[0,.15,.36,.7,1]);s.anim(body,'x',[140,140,145,145,140],[0,.22,.48,.75,1]);return 'eyes-head-torso-ordered-turn'
        if n==238:
            s.move(figure,['0 0','0 6','0 -47','0 4','0 0','0 0'],times=[0,.19,.43,.66,.79,1]);s.anim(body,'height',[57,45,65,41,57,57],[0,.19,.32,.66,.8,1]);s.anim(body,'width',[40,49,33,54,40,40],[0,.19,.32,.66,.8,1]);return 'crouch-stretch-flight-contact-squash'
        for sign in(-1,1):
            arm=s.group(figure,transform='translate(160 95)');p=s.group(arm);s.line(0,0,sign*18,34,W,5,p);s.move(p,[str(sign*x)for x in(-23,23,-23)],kind='rotate',duration=1.8)
            leg=s.group(figure,transform='translate(160 139)');p=s.group(leg);s.line(0,0,sign*10,18,W,5,p);s.move(p,[str(sign*x)for x in(23,-23,23)],kind='rotate',duration=1.8)
        s.move(figure,['0 0','0 -4','0 0','0 -4','0 0'],duration=1.8);return 'contralateral-limb-walk-double-frequency-bob'
    if n in {197,285,287,329,330,351,283,277}:
        if n==285:
            g,_=_word(s,'MOTION',59,82);cid,_=s.clip('path',d='M0 0H1V1H0Z');cl=next(x for x in s.defs if x.get('id')==cid);cl.remove(list(cl)[0])
            for i in range(90):
                x=45+i%18*13;y=63+i//18*14;p=s.rect(x,y,13.5,14.5,W,cl,rx=0);a=.17+((i*37)%89)/89*.55
                # Clip geometry ignores opacity; erase cells geometrically.
                s.anim(p,'width',[13.5,13.5,0,0,13.5],[0,a,min(a+.012,.95),.96,1],discrete=True)
            wrap=s.group(clip_path=f'url(#{cid})');s.body.remove(g);wrap.append(g);return 'progressive-noise-hole-glyph-erosion'
        if n==330:return _type_motion(s,'rows',source)
        if n==287:
            _star(s,160,96,44,color=C)
            for i in range(50):
                p=s.rect(109+(i*31)%102,49+(i*17)%98,3+i%4,3+i%3,W,opacity=.8)
                s.anim(p,'opacity',[.8,.8,0,0,.8],[0,.12,.7,.9,1])
            return 'noise-and-focus-resolution-without-wipe'
        if n==283:
            for layer,size in enumerate((32,16,8)):
                g=s.group()
                for row in range(4 if size==32 else 8 if size==16 else 16):
                    for col in range(6 if size==32 else 12 if size==16 else 24):
                        x=64+col*size;y=35+row*size;inside=(x-160)**2+(y-99)**2<48**2
                        s.rect(x,y,size,size,C if inside else D,g,rx=0)
                a=.06+layer*.25;b=a+.25;s.anim(g,'opacity',[0,0,1,1,0,0],[0,a,a+.002,b,min(b+.002,1),1],discrete=True)
            return 'coherent-scene-nearest-cell-resolution-steps'
        if n==197:
            base=_panel(s,42,37,236,122,'A')
            for i in range(7):
                cid,_=s.clip(x=42,y=37+i*17.5,width=236,height=18);v=s.group(clip_path=f'url(#{cid})');g=_panel(s,42,37,236,122,'A',v,'#134c59')
                s.move(g,[f'{18 if i%2 else -15} 0',f'{-12 if i%2 else 13} 0','0 0','0 0'],times=[0,.2,.4,1]);s.anim(v,'opacity',[.8,.8,0,0],[0,.35,.42,1])
            return 'clipped-offset-glitch-bands-resolve'
        cols,rows=(4,4)if n in{329,277}else(7,4)
        def cell_scene(parent,variant):
            g=s.group(parent);s.rect(43,36,234,126,'#174c58'if variant else D,g,rx=0)
            if variant:
                s.rect(175,60,66,68,C,g);s.line(66,135,244,135,W,5,g)
            else:
                s.circle(117,92,35,C,g);s.line(171,68,243,119,W,7,g)
            return g
        for i in range(cols*rows):
            x=43+i%cols*234/cols;y=36+i//cols*126/rows;w=234/cols;h=126/rows
            cid,_=s.clip(x=x,y=y,width=w+.2,height=h+.2);v=s.group(clip_path=f'url(#{cid})');a=cell_scene(v,False);b=cell_scene(v,True)
            rank=((i*11)%(cols*rows))/(cols*rows);start=.1+rank*.55
            if n==277:
                for node in(a,b):
                    pivot=s.group(v,transform=f'translate({x+w/2} 0)');v.remove(node);pivot.append(node);node.set('transform',f'translate({-x-w/2} 0)');s.move(pivot,['1 1','1 1','.03 1','1 1','1 1'],kind='scale',times=[0,.1+(i//cols+i%cols)*.04,.3+(i//cols+i%cols)*.04,.5+(i//cols+i%cols)*.04,1])
            s.anim(b,'opacity',[0,0,1,1,0],[0,start,start+.002,.94,1],discrete=True)
        return 'tile-front-back-axis-flips'if n==277 else'random-ranked-coherent-scene-cell-exchange'
    if n in {209,296,297,323,349,350}:
        if n==209:
            for i in range(3):
                e=s.ellipse(160,99,64,20+i*12,'none',stroke=C if i==0 else W,stroke_width=2)
                s.move(e,[f'{i*60} 160 99',f'{i*60+360} 160 99'],kind='rotate',duration=4+i)
            s.circle(160,99,8,C);return 'nested-projected-multi-axis-gyroscope-rings'
        if n==350:
            for i in range(12):
                a=i*math.tau/12;p=s.line(160+30*math.cos(a),98+30*math.sin(a),160+30*math.cos(a),98+30*math.sin(a),C,3)
                for attr,base,axis,head in [('x1',160,math.cos(a),False),('y1',98,math.sin(a),False),('x2',160,math.cos(a),True),('y2',98,math.sin(a),True)]:
                    s.anim(p,attr,[base+axis*r for r in([30,30,80,80,30]if head else[30,30,30,80,30])],[0,.1+i*.012,.38+i*.012,.6+i*.012,1])
            _word(s,'!',153,83,.9);return 'radiating-stroke-heads-then-tail-catchup'
        if n==349:
            pivot=s.group(transform='translate(160 98)');wheel=s.group(pivot);s.move(wheel,['0','360'],kind='rotate',duration=6)
            for i in range(12):
                arm=s.group(wheel,transform=f'rotate({i*30})');p=s.rect(30,-5,30,10,C if i%3 else W,arm);s.anim(p,'x',[30,51,30],duration=2.4,begin=i*.08)
            return 'radial-rotated-copies-phase-offset-radius'
        if n==297:
            # Fixed paint-order layers exchange copies at depth crossings.
            def depth(t,i):return math.sin(t*math.tau+i*math.tau/6)
            def rank(t,i):return sorted(range(6),key=lambda j:(depth(t,j),j)).index(i)
            for layer in range(6):
                for i in range(6):
                    a=i*math.tau/6;p=s.circle(0,0,15,C if i==0 else W)
                    s.sample(p,'cx',lambda t,a=a:160+102*math.cos(a+t*math.tau),count=41)
                    s.sample(p,'cy',lambda t,a=a:100+23*math.sin(a+t*math.tau),count=41)
                    s.sample(p,'r',lambda t,j=i:10+6*(depth(t,j)+1)/2,count=41)
                    s.sample(p,'opacity',lambda t,j=i,l=layer:(.35+.65*(depth(t,j)+1)/2) if rank(t,j)==l else 0,count=41,discrete=True)
            return 'orbital-view-projected-depth-size-brightness-and-sorted-occlusion'
        count=8 if n==323 else 1
        if n==296:s.circle(160,99,26,W)
        for i in range(count):
            p=s.circle(160,99,7,C if i==0 else W)
            s.sample(p,'cx',lambda t,j=i:160+85*math.cos((t+j/count)*math.tau));s.sample(p,'cy',lambda t,j=i:99+(20 if n==296 else 54)*math.sin((t+j/count)*math.tau))
            s.sample(p,'r',lambda t,j=i:7+3*math.sin((t+j/count)*math.tau))
        return 'elliptical-orbit-with-depth-size'if n==296 else'phase-continuous-coordinated-circular-repeat'
    if n in {214,237,269,270,280,292,305,309,320,322}:
        if n in{237,305}:return _aux(s,237,source)
        if n==280:
            for i,c in enumerate((C,'#7498ac')):
                g=s.group(opacity=.7);s.circle(130,97,38,c,g);s.rect(182,62,45,72,c,g)
                sign=1 if i else -1;s.move(g,[f'{sign*k} {-sign*k/2}'for k in(4,3,2,1,2,3,4)],discrete=True,duration=.9)
            return 'small-stepped-opposed-print-plate-registration'
        if n==270:
            for i in range(3):
                g=s.group();s.rect(64+i*74,72,44,44,C if i==1 else W,g)
                s.move(g,[f'{math.sin(j*1.3+i)*5:.3f} {math.cos(j*.9+i)*4:.3f}'for j in range(7)],duration=5+i*.3)
            return 'rigid-shape-low-frequency-independent-drift'
        if n==322:
            shapes=['M100 48L220 48L220 137L100 137Z','M113 42L225 55L225 141L113 131Z','M95 55L208 42L208 131L95 141Z','M100 48L220 48L220 137L100 137Z']
            sh=s.ellipse(160,148,61,8,B);p=s.path(shapes[0],C,2,fill=D)
            s.anim(p,'d',shapes);s.anim(sh,'cx',[160,144,177,160]);s.anim(sh,'rx',[61,67,54,61]);return 'rigid-card-yaw-linked-ground-shadow'
        if n==269:
            g=_panel(s,35,28,250,137,'A');s.move(g,['-3 1','2 -2','-1 2','3 -1','-3 1'],duration=6);return 'unified-camera-low-frequency-drift'
        if n==292:
            back=s.group();
            for i in range(7):s.line(30+i*48,34,10+i*48,162,D,3,back)
            s.move(back,['30 0','30 0','-20 0','-20 0','30 0'],times=[0,.1,.56,.85,1]);g=s.group();s.rect(30,75,78,58,C,g);s.move(g,['0 0','0 0','136 0','136 0','0 0'],times=[0,.1,.56,.85,1]);return 'foreground-and-background-opposed-travel'
        if n==309:
            cid,_=s.clip(x=50,y=28,width=220,height=137);v=s.group(clip_path=f'url(#{cid})')
            for layer,sp in enumerate((.3,1.2)):
                g=s.group(v)
                for i in range(7):
                    if layer:s.rect(92,36+i*47,150,30,C,g)
                    else:s.circle(65+i%3*78,48+i*39,18,D,g)
                s.move(g,['0 0',f'0 {-90*sp}','0 0'],duration=5)
            return 'common-scroll-different-vertical-layer-speeds'
        if n==214:
            for i in range(12):
                p=s.circle(35+(i*47)%250,30+(i*31)%125,2,D);s.anim(p,'cx',[35+(i*47)%250,47+(i*47)%250,35+(i*47)%250],duration=7)
            g=s.group();s.rect(43,65,65,65,C,g);s.move(g,['0 0','0 0','112 0','112 0','0 0'],times=[0,.12,.42,.8,1])
            p=s.circle(258,124,11,W);s.anim(p,'cy',[124,124,98,98,124],[0,.2,.52,.84,1]);return 'strong-lead-small-delayed-response-ambient-drift'
        if source=='catalog-ui-spatial-volumetric-menu':
            for i in range(3):
                plane=s.group()
                s.polygon('66,94 184,56 250,88 132,126',D,plane,
                          stroke=C if i==2 else W,stroke_width=2,opacity=.5+i*.23)
                for j in range(3):s.line(103+j*27,97-j*8.7,157+j*27,79.6-j*8.7,C,2,plane)
                s.move(plane,[f'0 {(i-1)*6}',f'0 {(i-1)*6}',f'{(i-1)*9} {(i-1)*29}',
                              f'{(i-1)*9} {(i-1)*29}',f'0 {(i-1)*6}'],times=[0,.12,.48,.77,1])
            return 'oblique-menu-planes-depth-separation-and-reunion'
        # Explicit relation of depth-separated planes with coherent tilt.
        for i in range(3):
            p=s.path(f'M{69+i*18} {38+i*23}L{238+i*7} {38+i*23}V{103+i*23}H{69+i*18}Z',C if i==2 else W,2,fill=D,opacity=.45+i*.23)
            s.move(p,['0 0',f'{(i+1)*9} {-i*5}',f'{-(i+1)*7} {i*3}','0 0'])
        return 'coherent-depth-layer-separation-parallax'
    if n in {255,289,290,344}:
        if n==255:
            s.rect(43,95,234,9,D);fill=s.rect(43,95,0,9,C);s.anim(fill,'width',[0,0,175.5,175.5,0],[0,.1,.6,.89,1])
            head=s.circle(43,99,7,W);s.anim(head,'cx',[43,43,218.5,218.5,43],[0,.1,.6,.89,1])
            for i in range(5):
                q=s.circle(43+i*58.5,99,4,D,stroke=W,stroke_width=1)
                if i<4:s.anim(q,'fill',[D,D,C,C,D],[0,.1+i*.16,.12+i*.16,.9,1],discrete=True)
            s.word('75%',136,133,.65);return 'luminous-progress-head-milestones-held-target'
        if n==344:
            if source=='catalog-ui-loading-progress-success':
                s.rect(44,87,232,12,D);r=s.rect(44,87,0,12,C);s.anim(r,'width',[0,0,232,232,0],[0,.12,.66,.9,1]);q=_check(s,151,125);_show(s,q,.69,.9);_discrete_words(s,['0%','50%','100%'],115,51,.7,start=.12,end=.92);return 'determinate-bar-then-success-state'
            drain=source=='catalog-game-hud-buff-timer';_ring(s,drain=drain)
            _discrete_words(s,['3','2','1','0'],150,80,1,start=.13,end=.72)
            w,_=s.word('EXPIRED'if drain else'READY',108 if drain else 122,152,.55);_show(s,w,.72,.94);return 'buff-depletion-countdown-expiry'if drain else'circular-charge-completes-ready-state'
        if n==289 or source=='catalog-game-hud-score-rollup':
            vals=['0','47','81','95','99','100']if n==289 else['1200','1720','2100','2390','2400']
            _discrete_words(s,vals,93 if n!=289 else 124,83,.9,start=.1,end=.94);return 'fixed-position-eased-numeric-replacement'
        for i in range(3):
            x=90+i*52;s.rect(x-3,64,41,62,D);cid,_=s.clip(x=x,y=66,width=35,height=57);v=s.group(clip_path=f'url(#{cid})');g=s.group(v)
            for row in range(6):s.word(str((i+row)%10),x+7,79+row*57,.85,parent=g)
            s.move(g,['0 0','0 0','0 -285','0 -285','0 0'],times=[0,.1,.43+i*.12,.92,1]);s.line(x,65,x+35,65,C,1)
        return 'fixed-window-vertical-digit-reels-independent-stop'
    if n in {202,233,254,257,273,304,307,319,347}:
        if n==254:return _masked_word(s,'glyph',source)
        if n==307:return _masked_word(s,'cover',source)
        if n==319:
            _,a,b=_scene_pair(s)
            for g in(a,b):s.move(g,['1 1','1 1','.02 1','1 1','1 1'],kind='scale',times=[0,.12,.45,.72,1])
            s.anim(b,'opacity',[0,0,1,1],[0,.45,.451,1],discrete=True);return 'single-scene-plane-edge-midpoint-face-swap'
        _,a,b=_scene_pair(s)
        if n==202:
            s.body.remove(a)if a in list(s.body)else None
            v=next(x for x in s.body if x.get('clip-path'))
            v.remove(a);v.append(a)
            geometry=list(a);rotation=s.group(a)
            for node in geometry:a.remove(node);rotation.append(node)
            s.move(a,['0 0','0 0','0 12','0 55','0 172','0 172'],times=[0,.16,.3,.43,.62,1]);s.move(rotation,['0 160 28','0 160 28','3 160 28','9 160 28','15 160 28','15 160 28'],kind='rotate',times=[0,.16,.3,.43,.62,1]);return 'outgoing-top-scene-accelerates-down-and-tilts'
        if n==347:
            s.move(a,['0 0','0 0','-252 0','-252 0','0 0'],times=[0,.14,.64,.88,1]);s.move(b,['252 0','252 0','0 0','0 0','252 0'],times=[0,.14,.64,.88,1]);return 'incoming-right-scene-pushes-old-left'
        s.anim(b,'opacity',[0,0,1,1,0],[0,.46,.461,.92,1],discrete=True)
        if n==273:
            # Shared circle outside scene layers remains exactly matched at cut.
            s.circle(160,98,33,C);q=s.circle(160,98,24,'none',stroke=W,stroke_width=2);_show(s,q,.465,.93);return 'matched-circle-geometry-hard-cut'
        if n==233:return 'one-step-complete-scene-replacement'
        overlay=s.group()
        for i in range(6):
            r=s.rect(-170-i*24,25,130+i*34,143,W,overlay,opacity=.08+i*.05,rx=0);s.move(r,['0 0','0 0','520 0','520 0','0 0'],times=[0,.15,.78,.93,1])
        return 'bright-cover-hidden-hard-cut'if n==304 else'accelerating-streak-covered-scene-cut'
    raise ValueError('Unimplemented reviewed auxiliary study '+str(n))


def render(title,key,source_id,asset_type,effects,components):
    if key not in BINDINGS:
        return None
    if source_id not in BINDINGS[key]:
        raise ValueError('Unknown reviewed study/source binding')
    n=176+STUDY_KEYS.index(key)
    source=source_id or PRIMARY_IDS[key]
    s=Scene(title,4)
    if 176<=n<=195:mode=_game(s,n,source)
    elif n in {196,197,202,209,214,233,237,238,254,255,257,269,270,273,277,280,283,285,287,289,290,292,296,297,304,305,307,309,319,320,322,323,324,329,330,344,347,349,350,351}:mode=_aux(s,n,source)
    elif n==198:mode=_masked_word(s,'glow',source)
    elif n==199:
        for i in range(5,0,-1):
            q=s.circle(160,98,19+i*9,C,opacity=.035*i);s.anim(q,'opacity',[.025*i,.11*i,.025*i])
        s.circle(160,98,17,W);mode='fixed-emissive-core-pulsing-radial-bloom'
    elif n==200:mode=_masked_word(s,'band'if source=='tx-color-band-sweep'else'fill',source)
    elif n==201:mode=_type_motion(s,{'tx-drop-bounce-in':'fall','tx-gravity-drop-out':'fallout','tx-raining-characters':'rain','tx-squash-landing':'squash'}[source],source)
    elif n in {203,204,205,206,207}:mode=_grid(s,{203:'center',204:'row',205:'scatter',206:'spiral',207:'diagonal'}[n],source)
    elif n==208:mode=_masked_word(s,'circle'if source=='tx-iris-reveal'else'star',source)
    elif n==210:mode=_masked_word(s,'ellipse',source)
    elif n in {211,212,213,235,317}:mode=_caption(s,{211:'hand',212:'cut',213:'title',235:'budget',317:'corner'}[n],source)
    elif n in {215,218,252}:
        cid,_=s.clip(x=55,y=46,width=210,height=112);v=s.group(clip_path=f'url(#{cid})');s.rect(55,46,210,112,D,v)
        for i in range(5):
            p=s.rect(10-i*13,47,13+i*5,109,C if i%2 else W,v,opacity=.07+i*.045);s.anim(p,'x',[10-i*13,10-i*13,300-i*13,300-i*13,10-i*13],[0,.1,.68,.9,1])
        if n==252:
            for i in range(3):
                p=s.circle(260-i*48,103,5+i*4,C,opacity=.2);s.anim(p,'cx',[260-i*48,52+i*37,260-i*48])
        mode={215:'clipped-light-band-on-retained-surface',218:'holographic-band-sheen-on-fixed-surface',252:'sweeping-source-opposed-flare-ghosts'}[n]
    elif n==216:mode=_type_motion(s,{'tx-flip-up-3d':'hinge-x','tx-swing-door':'hinge-y','tx-y-spin-stagger':'spin-y'}[source],source)
    elif n==217:
        if source=='catalog-game-reward-chest-open':
            lid=s.path('M100 81L220 81L220 103L100 103Z',W,2,fill=D)
            s.anim(lid,'d',['M100 81L220 81L220 103L100 103Z','M100 81L220 81L220 103L100 103Z','M100 98L220 98L220 103L100 103Z','M108 48L212 48L220 103L100 103Z','M108 48L212 48L220 103L100 103Z'],[0,.12,.25,.43,1])
            for i in range(5):
                x=84+i*38;p=s.polygon(f'154,116 {x},41 {x+12},41 166,116',C,opacity=0);s.anim(p,'opacity',[0,0,.18,.12,.12],[0,.25,.47,.78,1])
            gem=s.group();_star(s,160,123,17,gem)
            s.move(gem,['0 0','0 0','0 -61','0 -51','0 -53','0 -53'],times=[0,.4,.57,.66,.75,1]);s.anim(gem,'opacity',[0,0,1,1],[0,.4,.51,1])
            s.rect(100,112,120,46,D,stroke=C,stroke_width=2);s.rect(151,108,18,16,C);s.line(100,103,220,103,W,1)
        elif source=='catalog-ui-spatial-calendar-fold':
            _panel(s,108,70,104,90,'',color=D);_word(s,'25',140,105,1.1)
            def theta(t):return math.pi*.94*ease_in_out(progress(t,.12,.57))
            def page(t):
                a=theta(t);out=[]
                for u,v in[(-52,0),(52,0),(52,90),(-52,90)]:
                    z=-v*math.sin(a);p=400/(400-z);out.append(f'{160+u*p:.3f},{70+v*math.cos(a)*p:.3f}')
                return ' '.join(out)
            p=s.polygon(page(0),C,stroke=W,stroke_width=1.5);s.sample(p,'points',page,count=97);s.sample(p,'fill',lambda t:C if math.cos(theta(t))>=0 else D,count=97,discrete=True)
            word=s.group();_word(s,'24',-20,-15,1.1,word,color=B)
            s.sample(word,'transform',lambda t:f'translate(160 {70+45*math.cos(theta(t)):.3f}) scale(1 {abs(math.cos(theta(t))):.3f})',count=97);s.sample(word,'opacity',lambda t:1 if math.cos(theta(t))>0 else 0,count=97,discrete=True)
            s.rect(108,45,104,25,D);s.circle(130,70,4,W);s.circle(190,70,4,W);s.line(98,70,222,70,C,1,stroke_dasharray='3 4')
        elif source=='catalog-ui-material-paper-fold':
            s.rect(76,48,84,104,D);_panel(s,160,48,84,104,'B',color=D)
            def th(t):return math.pi*ease_in_out(progress(t,.12,.65))
            def quad(t):
                a=th(t);out=[]
                for u,v in[(0,-52),(84,-52),(84,52),(0,52)]:
                    p=380/(380-u*math.sin(a));out.append(f'{160+u*math.cos(a)*p:.3f},{100+v*p:.3f}')
                return ' '.join(out)
            face=s.polygon(quad(0),C,stroke=W,stroke_width=1.5);s.sample(face,'points',quad,count=97);s.sample(face,'fill',lambda t:C if math.cos(th(t))>=0 else D,count=97,discrete=True)
            shade=s.polygon(quad(0),B);s.sample(shade,'points',quad,count=97);s.sample(shade,'opacity',lambda t:.48*math.sin(th(t)),count=97);s.line(160,36,160,164,W,1,stroke_dasharray='3 4')
        else:
            _panel(s,77,41,166,117,'B',color=D)
            def edge(t):
                a=math.pi*.81*ease_in_out(progress(t,.12,.65));out=[]
                for u,v in[(0,0),(166,0),(166,117),(0,117)]:
                    p=400/(400+u*math.sin(a));out.append(f'{77+u*math.cos(a)*p:.3f},{100+(41+v-100)*p:.3f}')
                return ' '.join(out)
            p=s.polygon(edge(0),C,stroke=W,stroke_width=1.5);s.sample(p,'points',edge,count=97);s.line(77,32,77,168,W,1,stroke_dasharray='3 4')
        mode='source-specific-top-centre-or-left-hinge-and-content-reveal'
    elif n==219:mode=_type_motion(s,'horizontal-drop',source)
    elif n==220:
        cid,_=s.clip(x=39,y=38,width=242,height=111);v=s.group(clip_path=f'url(#{cid})');g=s.group(v)
        for i in range(3):_panel(s,43+i*160,44,148,100,str(i+1),g)
        s.move(g,['0 0','0 0','-236 0','-236 0','0 0'],times=[0,.1,.68,.88,1]);s.line(43,164,276,164,D);q=s.circle(43,164,5,C);s.anim(q,'cx',[43,43,276,276,43],[0,.1,.68,.88,1]);mode='clipped-horizontal-content-and-synchronized-scrub'
    elif n in {221,223,224,232,268,271,275,279,295,306,313,318,327,339,346,348}:mode=_ui(s,{221:'lift',223:'icons',224:'icons',232:'inline',268:'longpress',271:'magnetic',275:'modal',279:'lens',295:'optimistic',306:'stack',313:'password',318:'carousel',327:'pinch',339:'tilt',346:'pull',348:'radial'}[n],source)
    elif n==222:mode=_type_motion(s,'hover',source)
    elif n==225:
        cid,p=s.clip('path',d='M107 42H212V150H107ZM128 64V128H191V64Z',clip_rule='evenodd',fill_rule='evenodd');v=s.group(clip_path=f'url(#{cid})');s.rect(90,30,140,133,D,v)
        for i in range(8):
            p=s.rect(70+i*27,27,14,143,C if i%2 else W,v,opacity=.5);s.move(p,['0 0','27 0'])
        s.path('M107 42H212V150H107ZM128 64V128H191V64Z',W,2);mode='moving-texture-inside-fixed-geometric-glyph'
    elif n==226:
        s.rect(35,64,250,58,D);_discrete_words(s,['K','KY','KYOU','TODAY'],72,79,.85,start=.1,end=.93)
        p=s.line(70,116,246,116,C,2);_show(s,p,.12,.64);r=s.rect(68,72,185,41,C,opacity=.16);_show(s,r,.5,.65);mode='typed-composition-highlight-conversion-commit'
    elif n in {227,228}:mode=_type_motion(s,'slambig',source)
    elif n==229:mode=_type_motion(s,'jitter',source)
    elif n==230:
        s.rect(40,90,240,10,D);cid,_=s.clip(x=40,y=90,width=240,height=10);v=s.group(clip_path=f'url(#{cid})');p=s.rect(-50,90,55,10,C,v);s.anim(p,'x',[-50,-50,310,310],[0,.12,.87,1]);mode='bounded-indeterminate-segment-travels-through-track'
    elif n==231:mode=_masked_word(s,'ink',source)
    elif n==234:mode=_type_motion(s,'spiral',source)
    elif n in {236,316,340}:
        if n==316:
            for i,(cx,label) in enumerate(((84,'LINEAR'),(236,'EXP'))):
                s.rect(cx-53,35,106,119,'none',stroke=D,stroke_width=1,rx=0)
                pivot=s.group(transform=f'translate({cx} 94)');g=s.group(pivot)
                s.rect(-30,-30,60,60,W if i==0 else C,g)
                def scale(t,index=i):
                    u=progress(t,.12,.78)
                    return .06+1.29*u if index==0 else .06*22.5**u
                s.sample(g,'transform',lambda t,f=scale:f'scale({f(t):.5f})')
                _word(s,label,cx-(len(label)*31-11)*.32/2,161,.32)
            mode='equal-endpoint-linear-versus-exponential-scale-comparison'
        else:
            pivot=s.group(transform='translate(160 99)');g=s.group(pivot)
            if n==340 and source=='badge-pop':
                s.rect(116,63,75,75,D);s.rect(129,81,48,30,'none',stroke=W,stroke_width=2);s.path('M129 81L153 99L177 81',W,2);pivot.set('transform','translate(190 65)');s.circle(0,0,13,C,g);s.word('3',-5,-8,.6,parent=g,color=B)
            else:s.rect(-35,-35,70,70,C,g)
            if n==340:s.move(g,['0 0','0 0','1.2 1.2','.96 .96','1 1','1 1'],kind='scale',times=[0,.13,.38,.49,.6,1]);mode='uniform-attached-badge-pop-overshoot-settle'
            else:s.move(g,['1 1','.8 1.2','1.15 .85','.94 1.06','1 1','1 1'],kind='scale',times=[0,.25,.4,.54,.7,1]);mode='anchored-jelly-squash-stretch-decay'
    elif n in {239,246,325}:mode=_type_motion(s,'justify'if n==239 else'wrap'if n==246 else'phraselayout'if source=='tx-phrase-line-break'else'phrase',source)
    elif n==240:
        if source=='tx-hormozi-caption':_discrete_words(s,['MAKE','MORE','MONEY'],92,80,.9,start=.1,end=.94)
        else:
            s.word('ONE',40,85,.7);p=s.group(transform='translate(180 99)');g=s.group(p);s.word('KEY',-35,-14,.8,parent=g);s.move(g,['1 1','1 1','1.3 1.3','1.1 1.1','1 1'],kind='scale',times=[0,.15,.3,.5,1])
        mode='whole-keyword-scale-emphasis'
    elif n==274:
        for column,cx in enumerate((91,228)):
            cid,_=s.clip(x=cx-56,y=30,width=112,height=134);v=s.group(clip_path=f'url(#{cid})')
            for i in range(6):
                g=s.group(v);s.word(('PARIS','ROME','TOKYO')[((i if column==0 else 5-i)%3)],-40,-8,.55,parent=g)
                sign=1 if column==0 else-1
                s.sample(g,'transform',lambda t,j=i,x=cx,sg=sign:f'translate({x+sg*13*math.sin((j*.8+t*math.tau)):.4f} {31+((j*33-t*132)%198):.4f})')
        mode='mirrored-opposed-wave-word-columns'
    elif n in {241,242,243,244,245,247,248,249,251,262,278,281,282,293,314,315,321,334,335,337}:mode=_type_motion(s,{241:'assemble',242:'counterweight',243:'explode',244:'ribbon',245:'collision',247:'decode',248:'tunnel',249:'weight',251:'shadow',262:'credits',278:'blur-slide',281:'focus',282:'striped',293:'slices',314:'vanish',315:'mask-x'if source=='tx-slide-x-mask'else'mask-y',321:'crawl',334:'pointer-weight',335:'repel'if source=='tx-proximity-repel'else'magnetic',337:'particle-type'}[n],source)
    elif n in {250,267}:
        if n==250:s.word('LOAD',60,83,.8)
        for i in range(3):
            x=216+i*23 if n==250 else 110+i*50;p=s.circle(x,104,4 if n==250 else 9,C if i==1 else W);s.anim(p,'cy',[104,84 if n==267 else 94,104,104],begin=i*.16,duration=1.4);s.anim(p,'opacity',[.2,1,.2,.2],begin=i*.16,duration=1.4)
        mode='stationary-label-phase-dots'if n==250 else'phase-offset-three-dot-loader'
    elif n==253:
        _panel(s,34,29,252,139,'',color=D);w,_=s.word('MOTION',79,85,.8);_show(s,w,.3,.83)
        top=s.rect(34,29,252,69,B,rx=0);bot=s.rect(34,98,252,70,B,rx=0);s.anim(top,'height',[69,69,12,12,69],[0,.12,.45,.85,1]);s.anim(bot,'y',[98,98,156,156,98],[0,.12,.45,.85,1]);s.anim(bot,'height',[70,70,12,12,70],[0,.12,.45,.85,1]);mode='opposed-vertical-letterbox-opening'
    elif n==256:
        w,_=s.word('SUMMER',64,82,1);s.anim(w,'opacity',[0,0,1,1,0],[0,.43,.431,.92,1],discrete=True)
        for i in range(5):
            p=s.ellipse(-50,99,47+i*14,70+i*6,C if i%2 else W,opacity=.08+i*.035);s.anim(p,'cx',[-50,-50,160,380,380],[0,.1,.43,.73,1])
        mode='maximum-light-cover-before-title-arrival'
    elif n==258:
        def xy(t):return(160+103*math.cos(t*math.tau),99+48*math.sin(t*math.tau))
        for i in range(5):
            p=s.circle(*xy(-i*.026),9-i*1.3,C if i==0 else W,opacity=1-i*.16);s.sample(p,'cx',lambda t,j=i:xy(t-j*.026)[0]);s.sample(p,'cy',lambda t,j=i:xy(t-j*.026)[1])
        mode='same-path-delayed-pointer-followers'
    elif n==259:
        for i,text in enumerate(('MOTION','DESIGN','SYSTEM')):
            cid,_=s.clip(x=58,y=39+i*43,width=210,height=35);v=s.group(clip_path=f'url(#{cid})');g,_=s.word(text,63,42+i*43,.8,parent=v);s.move(g,['0 40','0 40','0 0','0 0','0 -40'],times=[0,.1+i*.08,.35+i*.08,.85,1])
        mode='staggered-whole-line-fixed-slot-rise'
    elif n==260:
        kind={'diagonal-wipe':'diagonal','image-clip-scrub':'inset','mask-wipe':'rect','svg-mask-reveal':'circle','tr-wipe':'rect'}[source];mode=_masked_word(s,kind,source)
    elif n in {261,276,288}:mode=_travel(s,'momentum'if n==276 else'nudge'if n==288 else'smooth'if source=='smooth-arrival'else'linear')
    elif n in {263,286}:
        p=s.path('M111 61C133 38 193 33 215 70C244 100 207 147 171 148C127 166 83 123 111 61Z',C,2,fill=D)
        s.anim(p,'d',['M111 61C133 38 193 33 215 70C244 100 207 147 171 148C127 166 83 123 111 61Z','M99 75C127 39 206 49 222 75C235 108 194 155 158 142C112 153 92 112 99 75Z','M111 61C133 38 193 33 215 70C244 100 207 147 171 148C127 166 83 123 111 61Z']);mode='compatible-local-curvature-organic-contour'
    elif n in {264,265,266}:mode=_list(s,'alternate'if n==264 else'collapse'if n==266 else'stagger',source)
    elif n==272:mode=_masked_word(s,'marker',source)
    elif n==284:mode=_masked_word(s,'neon',source)
    elif n in {291,310,312}:mode=_particles(s,'sparkle'if n==291 else'coalesce'if n==312 else'burst')
    elif n==294:
        for i,sign in enumerate((-1,1)):
            p=s.rect(34,37+i*99,252,24,C);s.move(p,[f'{sign*270} 0',f'{sign*270} 0','0 0','0 0',f'{sign*270} 0'],times=[0,.1,.4,.89,1])
        w,_=s.word('WARNING',68,85,.9);_show(s,w,.43,.9);mode='opposed-warning-bands-before-warning-title'
    elif n==298:
        if source=='catalog-game-reward-achievement':
            g=_panel(s,55,25,210,53,'',color=D);s.move(g,['0 -75','0 -75','0 4','0 0','0 0','0 -75'],times=[0,.1,.35,.47,.86,1]);s.word('UNLOCKED',112,44,.5,parent=g)
        else:
            w,_=s.word('CHAPTER 4'if source=='catalog-game-cinematic-chapter-intro'else'QUEST',96,46,.45);_show(s,w,.12,.91)
            p=s.line(75,87,75,87,C,2);s.anim(p,'x2',[75,75,245,245,75],[0,.24,.48,.9,1]);g,_=s.word('MOTION',78,107,.8);_show(s,g,.46,.9)
        mode='ordered-number-rule-title-or-achievement-banner'
    elif n in {299,300}:mode=_draw_strokes(s,signature=source=='svg-signature',brush=source in{'lk-handwrite','tx-brush-write-on'})
    elif n==301:
        silhouettes=['M89 62H100V118H123V129H89Z',
            'M135 129L151 62H164L181 129H169L164 109H150L146 129ZM153 98H162L158 77Z',
            'M193 62H213Q237 62 227 92Q242 122 216 129H193ZM205 74V88H214Q223 80 214 74ZM205 101V117H216Q227 109 216 101Z']
        for i,d in enumerate(silhouettes):
            p=s.path(d,C,2,stroke_dasharray='360 360',stroke_dashoffset=360,fill_rule='evenodd');s.anim(p,'stroke-dashoffset',[360,360,0,0,360],[0,.1+i*.04,.48+i*.04,.9,1])
            q=s.path(d,'none',0,fill=C,fill_rule='evenodd');_show(s,q,.54+i*.03,.9)
        mode='glyph-outline-trace-before-interior-fill'
    elif n==302:
        if source=='catalog-data-story-rank-ladder':
            for i in range(3):
                g=s.group();s.rect(60,36+i*41,200,31,C if i==2 else D,g);_word(s,'ABC'[i],76,43+i*41,.6,g)
                if i<2:_word(s,str([82,76][i]),211,43+i*41,.6,g);s.move(g,['0 0','0 0','0 41','0 41'],times=[0,.35,.6,1])
                else:
                    for j,value in enumerate(('71','80','90')):
                        nvalue,_=_word(s,value,211,125,.6,g)
                        s.anim(nvalue,'opacity',([1,1,0,0]if j==0 else[0,1,1,0,0]if j==1 else[0,0,1,1]),([0,.08,.16,1]if j==0 else[0,.16,.25,.3,1]if j==1 else[0,.3,.31,1]),discrete=True)
                    s.move(g,['0 0','0 0','32 0','32 -82','0 -82','0 -82'],times=[0,.3,.42,.62,.75,1])
            mode='score-increase-before-outside-overtake-and-promoted-rank'
        else:
            def d(t,i):
                p=ease_in_out(progress(t,.28,.69));return 2*p if i==0 else i-p
            def offset(t):return 115*ease_in_out(progress(t,.1,.34))*(1-ease_in_out(progress(t,.62,.85)))
            def transform(t,i):
                dep=d(t,i);sc=1-.14*dep;x=149+(offset(t)if i==0 else 0);y=123-dep*25
                return f'translate({x:.3f} {y:.3f}) scale({sc:.3f})'
            for i,frontcopy in[(0,False),(2,False),(1,False),(0,True)]:
                g=s.group();_panel(s,-58,-34,116,68,'',g,D);_word(s,'0'+str(i+1),-43,-21,.7,g);s.sample(g,'transform',lambda t,j=i:transform(t,j),count=97)
                if i==0:s.sample(g,'opacity',lambda t,f=frontcopy:(1 if(t<.45)==f else 0)*(.55+.45*(1-d(t,0)/2)),count=97,discrete=True)
                else:s.sample(g,'opacity',lambda t,j=i:.55+.45*(1-d(t,j)/2),count=97)
            mode='front-card-outside-detour-reinserted-behind-advancing-stack'
    elif n==303:mode=_masked_word(s,'circle',source)
    elif n==308:mode=_masked_word(s,'brush',source)
    elif n==311:
        if source=='catalog-game-reward-level-up':
            _word(s,'LEVEL',123,34,.45)
            before,_=_word(s,'7',143,68,1.7)
            after,_=_word(s,'8',143,68,1.7,color=C)
            s.anim(before,'opacity',[1,1,0,0],[0,.44,.441,1],discrete=True)
            s.anim(after,'opacity',[0,0,1,1],[0,.44,.441,1],discrete=True)
            ring=s.circle(160,96,16,'none',stroke=C,stroke_width=2)
            s.anim(ring,'r',[16,16,58,73,16],[0,.47,.71,.88,1])
            s.anim(ring,'opacity',[0,0,.8,0,0],[0,.47,.55,.88,1])
            for i in range(14):
                angle=i*math.tau/14
                p=s.circle(160,96,2+i%3,C if i%3 else W)
                start=.47+i*.002;end=.76+i*.002
                s.anim(p,'cx',[160,160,160+math.cos(angle)*91,
                               160+math.cos(angle)*101], [0,start,end,1])
                s.anim(p,'cy',[96,96,96+math.sin(angle)*64,
                               108+math.sin(angle)*64], [0,start,end,1])
                s.anim(p,'opacity',[0,0,1,0,0],[0,start,start+.02,.88,1])
            label,_=_word(s,'LEVEL UP',91,150,.55)
            _show(s,label,.53,.94)
            mode='level-number-change-before-ring-and-particle-celebration'
        elif source=='catalog-ui-feedback-confetti-rain':
            for i in range(25):
                p=s.rect(35+(i*47)%250,-10,5,9,C if i%3 else W);s.anim(p,'y',[-10,175],begin=i*.07,duration=2.5);s.move(p,['-10 0','8 0','-10 0'],duration=2)
            s.word('THANKS',78,86,.9);mode='falling-confetti-behind-readable-result'
        elif source in{'catalog-ui-control-heart-like','catalog-ui-feedback-heart-burst'}:
            s.path('M160 130C145 117 120 102 124 82C127 64 149 63 160 79C173 61 196 66 196 84C198 104 176 119 160 130Z',C,3,fill=D)
            for i in range(6):
                p=s.circle(160,99,4,C);s.anim(p,'cx',[160,160,98+i*25,98+i*25],[0,.2,.65,1]);s.anim(p,'cy',[99,99,36+abs(i-2.5)*9,36+abs(i-2.5)*9],[0,.2,.65,1]);s.anim(p,'opacity',[0,1,0,0],[0,.23,.65,1])
            mode='heart-confirmation-upward-reaction-fan'
        else:mode=_particles(s,'burst');w,_=s.word('LEVEL UP'if source=='catalog-game-reward-level-up'else'DONE',100,143,.5);_show(s,w,.5,.92)
    elif n==326:
        s.path('M35 148L85 128L140 51L196 92L285 148',C,2);s.line(35,151,285,151,D)
        p=s.line(35,40,35,157,W,1);s.anim(p,'x1',[35,285]);s.anim(p,'x2',[35,285]);q=s.circle(160,93,8,C);s.anim(q,'r',[8,15,36,24,8],[0,.2,.43,.65,1]);mode='shared-playhead-intensity-envelope-response'
    elif n==328:
        s.rect(30,27,260,140,'none',stroke=D,stroke_width=1);s.line(30,55,290,55,D)
        g=s.group();s.word('BRAND',-72,-14,1,parent=g);s.sample(g,'transform',lambda t:f'translate({160-88*ease_in_out(progress(t,.15,.65)):.4f} {109-66*ease_in_out(progress(t,.15,.65)):.4f}) scale({1.4-1.02*ease_in_out(progress(t,.15,.65)):.4f})')
        for i in range(5):p=s.rect(61,111+i*19,190-i%2*41,5,D);s.anim(p,'y',[111+i*19,75+i*19])
        mode='same-headline-shrinks-into-fixed-header-logo'
    elif n==331:
        if source=='tx-telop-zabuton':
            # Paint the support first, then keep the caption visible only while
            # it is fully expanded. Text exits before the support contracts.
            plate=s.rect(160,72,0,51,C)
            times=[0,.1,.3,.72,.82,.94,1]
            s.anim(plate,'x',[160,160,47,47,47,160,160],times)
            s.anim(plate,'width',[0,0,232,232,232,0,0],times)
            caption,_=_word(s,'MOTION',72.5,82,color=B)
            s.anim(caption,'opacity',[0,0,1,1,0,0],
                   [0,.32,.38,.68,.76,1])
            mode='support-plate-expands-caption-arrives-exits-before-contraction'
        else:
            _word(s,'MOTION',59,82);plate=s.rect(47,72,0,51,C);s.anim(plate,'x',[47,47,47,279,279],[0,.12,.4,.65,1]);s.anim(plate,'width',[0,0,232,0,0],[0,.12,.4,.65,1]);mode='solid-plate-leading-edge-then-trailing-reveal'
    elif n==332:
        _word(s,'BULGE',81,83);cid,p=s.clip('circle',cx=42,cy=99,r=44);v=s.group(clip_path=f'url(#{cid})');g=s.group(v);s.word('BULGE',81,83,1,parent=g,color=C)
        s.sample(p,'cx',lambda t:42+236*math.sin(math.pi*t)**2);s.sample(g,'transform',lambda t:f'translate({-.25*(42+236*math.sin(math.pi*t)**2):.4f} -24.75) scale(1.25)');mode='pointer-local-magnified-glyph-window'
    elif n==333:
        s.word('FRONT',82,82);cid,p=s.clip(x=44,y=59,width=0,height=82);v=s.group(clip_path=f'url(#{cid})');s.rect(44,59,234,82,B,v);s.word('BACK',95,82,parent=v,color=C);s.anim(p,'width',[0,0,234,234,0],[0,.1,.68,.85,1])
        cursor=s.group();s.pointer(0,0,cursor);s.move(cursor,['44 106','44 106','278 106','278 106','44 106'],times=[0,.1,.68,.85,1]);line=s.line(44,62,44,138,C,2);s.anim(line,'x1',[44,44,278,278,44],[0,.1,.68,.85,1]);s.anim(line,'x2',[44,44,278,278,44],[0,.1,.68,.85,1]);mode='pointer-horizontal-boundary-between-two-fixed-texts'
    elif n==336:mode=_masked_word(s,'spotlight',source)
    elif n==338:
        s.word('MOTION',75,84,.8);r=s.rect(55,63,0,0,'none',stroke=C,stroke_width=2);s.anim(r,'width',[0,0,211,211,0],[0,.14,.62,.87,1]);s.anim(r,'height',[0,0,67,67,0],[0,.14,.62,.87,1]);g=s.group();s.pointer(0,0,g);s.move(g,['55 63','55 63','266 130','266 130','55 63'],times=[0,.14,.62,.87,1]);mode='fixed-word-pointer-dragged-diagonal-highlight-box'
    elif n==341:
        for y,c in((65,C),(125,W)):
            s.path(f'M40 {y}Q160 {y-70} 280 {y}',D,1)
            for i in range(5):
                q=s.circle(40+i*60,y-40*math.sin(i*math.pi/4),5,'none',stroke=c,stroke_width=1)
                if y==125:_show(s,q,.03+i*.18,.98)
            p=s.circle(40,y,9,c);s.sample(p,'cx',lambda t:40+240*t);s.sample(p,'cy',lambda t,yy=y:yy-40*math.sin(t*math.pi))
        mode='key-pose-guides-versus-progressive-path-samples'
    elif n==342:
        # Distinct standard easing contracts; the primary is CSS ease.
        controls={'e-apple':(.25,.1,.25,1),'e-glide':(.4,0,.2,1),'e-house':(.83,0,.17,1),'e-inexpo':(.7,0,.84,0),'e-inout':(.65,0,.35,1),'e-md3':(.2,0,0,1),'e-md3a':(.3,0,1,1),'e-md3e':(.05,.7,.1,1),'e-outexpo':(.16,1,.3,1),'e-quint':(.22,1,.36,1),'e-whip':(.9,0,.1,1)}
        curves={'e-linear':lambda t:t,'e-sine':lambda t:-(math.cos(math.pi*t)-1)/2,'e-circ':lambda t:math.sqrt(max(0,1-(t-1)**2)),'slowinout':lambda t:4*t*t*t if t<.5 else 1-(-2*t+2)**3/2}
        f=_bezier(*controls[source])if source in controls else curves[source]
        if source=='slowinout':
            for i,(label,color) in enumerate((('LINEAR',W),('EASED',C))):
                y=73+i*66
                _word(s,label,39,y-37,.32,color=color)
                s.line(39,y+10,281,y+10,D)
                s.line(281,y-13,281,y+13,D,1,stroke_dasharray='2 4')
                p=s.circle(39,y,9,color)
                s.sample(p,'cx',lambda t,index=i:39+242*(progress(t,.1,.82) if index==0 else f(progress(t,.1,.82))))
            mode='simultaneous-linear-and-eased-two-row-travel-comparison'
        else:
            s.line(35,147,157,147,D);s.line(35,147,35,37,D);pts=' '.join(f'{35+122*i/60:.4f},{147-110*f(i/60):.4f}'for i in range(61));s.el('polyline',points=pts,fill='none',stroke=C,stroke_width=2)
            p=s.circle(35,147,4,W);s.sample(p,'cx',lambda t:35+122*t);s.sample(p,'cy',lambda t:147-110*f(t));s.line(187,109,283,109,D);p=s.circle(187,99,10,C);s.sample(p,'cx',lambda t:187+96*f(t));mode='named-easing-curve-synchronized-value-and-travel'
    elif n==343:
        if source=='tx-stamp-cutout':
            background=s.rect(0,0,320,178,B,rx=0)
            s.anim(background,'fill',[B,'#173d46','#dfe9e6','#213742','#213742'],
                   [0,.1,.4,.7,1],discrete=True)
            for i,(text,scale) in enumerate((('CATCH',1.12),('ME',1.85),('NOW',1.5))):
                start=.1+i*.3;end=start+.3
                page=s.group()
                anchor=s.group(page,transform='translate(160 98)')
                drop=s.group(anchor);tilt=s.group(drop)
                half=(len(text)*31-11)*scale/2+20
                outline=f'{-half},-37 {half-8},-42 {half+2},29 {half-9},38 {-half+5},35'
                shadow=s.group(tilt,transform='translate(5 6)')
                s.polygon(outline,'#061014',shadow,opacity=.55)
                paper=W if i!=1 else C
                s.polygon(outline,paper,tilt)
                s.polygon(f'{half-23},-40 {half-8},-42 {half-7},-24',C if i!=1 else W,tilt)
                s.polygon(f'{-half-14},22 {-half-8},6 {-half+1},25',paper,tilt)
                s.word(text,-(len(text)*31-11)*scale/2,-14*scale,scale,
                       parent=tilt,color=B,width=5.2)
                beats=[0,start,start+.035,start+.07,start+.105,1]
                s.move(drop,['0 -44','0 -44','0 -16','0 3','0 0','0 0'],
                       times=beats,discrete=True)
                sign=-1 if i%2==0 else 1
                s.move(tilt,[str(sign*8),str(sign*8),str(-sign*4),str(sign*2),'0','0'],
                       kind='rotate',times=beats,discrete=True)
                if i<2:s.anim(page,'opacity',[0,1,0,0],[0,start,end,1],discrete=True)
                else:s.anim(page,'opacity',[0,1,1],[0,start,1],discrete=True)
            mode='thick-printed-paper-cutouts-step-land-over-changing-color-fields'
        else:
            _star(s,160,98,81,color=D,n=8);pivot=s.group(transform='translate(160 98)');g=s.group(pivot);s.word('POP',-45,-15,1.1,parent=g);s.move(g,['.8 .8','1.1 1.1','1 1','1 1'],kind='scale');mode='whole-word-printed-comic-pop'
    elif n==345:mode=_cube(s)
    else:raise ValueError('No explicit reviewed contract for '+key)
    return s.finish('reviewed-b-'+mode)
