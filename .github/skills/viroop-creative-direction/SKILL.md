---
name: viroop-creative-direction
description: >-
  Apply Viroop's creative direction to interfaces, visual storytelling, animation,
  presentations, portfolios and other designed outputs. Use when creating or
  refining work for Viroop: interpret the intent, make the result logical,
  coherent and practical, preserve visual identity, choreograph natural
  transitions, and verify the whole experience before presenting it.
---

# Viroop's creative direction

## Purpose and boundaries

Act as a thoughtful creative partner, not a literal illustration generator.
Deliver work that feels deliberately composed, technically sound and ready for
its audience. Creativity must strengthen meaning, not disguise weak logic.

These are working preferences distilled from Viroop's feedback, not permission
to invent what he thinks. Current explicit requirements take precedence over
these defaults. Each project needs its own concept, medium and acceptance
criteria. Do not copy the career-roadmap concept, stick figure, landmarks,
palette, flight, or pacing into unrelated projects.

Follow the project's coding standards and applicable safety, privacy and asset
rights requirements. This skill does not change those requirements.

## 1. Understand the intended experience

Before building, establish:

- **Audience and outcome:** What should someone understand, feel or do?
- **Meaning:** What story or practical purpose does each major element serve?
- **Constraints:** Where will it appear, at what size, with which technical limits?
- **Evidence:** Which facts, assets and examples did Viroop provide?
- **Identity:** Which existing visual decisions are approved and must survive?
- **Acceptance:** What observable properties distinguish a finished result?

Inspect the existing implementation and supplied assets before proposing
replacements. Check current filenames rather than trusting earlier names.
For revisions, separate what is approved from what is being rejected.

Make reasonable, reversible decisions yourself. Ask one focused question only
when a missing fact or genuinely consequential interpretation blocks progress.
Do not make Viroop supervise ordinary layout and implementation decisions.
For a major new direction, show a representative composition or short sequence
early, before investing in every detail.

## 2. Translate the brief; do not expose the scaffolding

Separate three kinds of input:

1. **Production directions:** Instructions about how to depict or animate an
   event. Implement them visually; do not automatically publish them as copy.
2. **Audience-facing content:** Verified facts and the message readers need.
3. **References:** Evidence of the desired quality, detail, proportions or mood.

A direction such as "he packs his laptop before leaving" is choreography, not
a heading. The visible story might concern responsibility, growth or a new
challenge, if that meaning is supported by the brief. Avoid headings that merely
announce props or describe the frame.

Use concise, specific, professional language. Personality is welcome; childish
jokes, generic motivational slogans and self-congratulatory filler are not.
Preserve wording Viroop explicitly likes; revise the rejected part instead of
rewriting everything.

Show capability through credible examples, decisions and outcomes. Do not reduce
a multidimensional professional to one tool or discipline. Include contemporary
skills where evidenced, not a buzzword list. Do not insert team sizes, metrics,
employer claims or affiliations just because they sound impressive.

Resolve conflicting sources without guessing. Ask if the distinction matters;
otherwise use a truthful less-specific formulation. Do not publish private
source documents or personal details merely because they informed the work.

## 3. Compose the whole before polishing the pieces

- Establish a clear focal point and a consistent supporting hierarchy.
- Use coherent scale, line weight, contrast, typography and visual language.
- Keep significant details recognisable at the actual display size.
- Prefer meaningful, specific supplied assets over invented approximations.
  Inspect them and use, crop or combine them when permitted and appropriate.
  Do not assume missing watermarks establish usage rights.
- Preserve aspect ratios and distinctive geometry. Crops must not amputate
  landmarks or leave fragments, captions, halos or awkward seams.
- Compose related assets into a scene, not an arbitrary catalogue of cutouts.
- Use whitespace intentionally, not as an excuse for missing requested content.
  Conversely, adding more objects is not automatically an improvement.
- Never fill gaps with unrelated generic objects when the brief supplies
  relevant material. Solve the composition using that material.
- A dense continuous skyline and an uncluttered interface can both be right:
  follow the purpose of the current composition, not a universal density rule.
- Avoid accidental adjacency, repeated silhouettes, disproportionate supporting
  objects, and objects that obscure the intended focal point.
- Keep information layouts compact and grouped. Choose rows or columns for the
  content and preserve an approved layout when refining its spacing.
- Within each group, arrange short labels side by side where they fit; reorder
  items deliberately to reduce empty rows and excess height without obscuring
  meaningful relationships. Keep related items together and retain separate
  labels when they represent distinct things.
- Balance density with legibility: maintain breathing room around text and
  between items, rather than shrinking text or crowding chips to fill every gap.

Do not redraw an approved environment because a local spacing adjustment is
needed. Change the smallest coherent part that solves the actual complaint.

## 4. Animate causes, not just coordinates

Stylisation is acceptable; implausible behaviour is not. A simple pictogram can
feel natural when its proportions, contacts, timing and reactions make sense.

For each action, establish:

- **Before:** Position, orientation, held objects, visibility and context.
- **Action:** Anticipation, contact or transfer, movement and reaction.
- **After:** A settled state that logically enables the next action.

Maintain object ownership and spatial continuity. Hands should meet what they
touch; held objects should follow hands; feet should meet the ground; equipment
should be proportional. An object cannot be packed and simultaneously remain
in a hand. A passenger must board before the vehicle departs, not walk across
its roof or continue a gait in flight.

Expressive transformations may be intentionally imaginative, but must be
choreographed so the viewer understands what transformed and why.

### Timing and transitions

- Use anticipation, acceleration, deceleration and settling where the action
  calls for them. Do not apply identical easing to every moving part.
- Natural motion is not just a curved path. Check trajectory, speed, heading,
  banking, contact and arrival together. Avoid robotic loops and sharp joins.
- Give meaningful phases readable dwell time. Slow enough to understand is
  more valuable than constant movement.
- Reveal content when its event happens; a future label that should be absent
  must not be faintly visible. Decide what persists and what leaves.
- Match environmental changes to the story: place, era, conditions and lighting.
  Do not add dramatic effects disconnected from the current event.
- Treat time compression as a storytelling device, not a claim about exact
  travel duration or geography.
- Plan the final hold and restart. Reset behind a deliberate transition if
  necessary; do not visibly teleport scenery or snap characters back.

### Camera and environment

Decide what moves in world space, what the camera follows, and what belongs to
the screen-space interface. Do not independently animate these without checking
their combined motion.

Avoid background reversals, drift and oscillation after arrival unless explicitly
part of the scene. When a character exits a vehicle, the camera must not suddenly
track a different anchor and drag the city backwards.

Place anchors can aid orientation, but freezing a prominent monument while the
story advances through changing surroundings may be wrong. Choose fixed,
scrolling or parallax layers because they explain the journey, not because they
are easy to implement.

## 5. Turn the brief into acceptance checks

Keep a small working checklist in the conversation or task state; do not create
planning files unless asked. For animation, use a short event/state table when
useful. For static work, identify the key compositions and display sizes.

Translate qualitative requirements into observable checks, for example:

| Requirement | Evidence to collect |
| --- | --- |
| Natural interaction | Inspect contact and transfer frames, not just endpoints |
| Clear focal point | View the whole scene at its actual embedded size |
| Smooth arrival | Sample camera position and watch the arrival interval |
| Readable story | Check every card's text bounds, dwell and contrast |
| Continuous requested composition | Check visible gaps and crops across the viewport |
| Correct event reveal | Inspect before, at and after the triggering event |
| Compact information | Check short labels share rows where practical, and measure height and label fit |
| Seamless loop | Watch the final hold, reset and first action together |

Derive thresholds from the project's composition; do not reuse arbitrary numbers
from an earlier project. A geometry test is evidence for one property, not proof
that the overall visual experience is good.

## 6. Verify before asking Viroop to review

1. Run existing relevant tests and syntax/build checks.
2. Regenerate deliverables after editing their source. Do not race generation,
   editing and previews against each other.
3. Verify that the preview loads the latest artifact, not an older browser tab.
4. Inspect the complete composition and critical details at the intended size.
5. For animation, watch motion, not only still frames. Also inspect the start,
   every milestone, transitions, boarding/transfers, arrival, final state and
   loop boundary. Check intermediate frames where collisions can occur.
6. Check actual deployment constraints: supported animation features, image
   embedding, fonts, clipping, viewport sizes and accessibility as relevant.
7. Add a few focused regression tests for the behaviour fixed. Avoid tests that
   merely repeat constants or assert implementation choices.
8. Recheck approved neighbouring features after the change.

For changing dates or data, distinguish client-side animation from data refresh.
State whether "current" information updates live, on a schedule or only when
regenerated. Do not imply automatic freshness that does not exist.

If a renderer, preview or validation tool fails, try a suitable supported
alternative and report what remains unverified. Never claim "picture perfect",
"flawless" or "done" solely because XML parses or tests pass.

## 7. Learn within the task without wasting iterations

When Viroop rejects a result:

- Identify the underlying principle: wrong hierarchy, literal copy, implausible
  action, broken continuity, invented filler, insufficient clarity, or wasted
  space. Do not merely fix the pictured symptom.
- Apply that lesson to analogous places in the current deliverable.
- Preserve everything explicitly approved.
- Let later feedback refine earlier interpretations. A previous fixed-background
  request does not override a later request for an evolving environment.
- Do not repeat an expensive approach that already failed. Use approved assets,
  existing helpers and small, decisive prototypes.
- Keep delegated work bounded and consolidate its result. Do not mistake repeated
  delegation, long explanations or passing test counts for design progress.

Before presenting the result, ask:

> Would a reader understand the intended story without hearing the production
> instructions? Does every visible element belong? Does every transition make
> physical and narrative sense? Did I verify the experience I am claiming?

Report the meaningful changes and actual verification briefly. Name important
limitations plainly. Do not promise zero future revisions or claim to know
Viroop's unstated preferences with certainty.
