# RML patterns for a Discera game

The building blocks the starter game in `assets/templates/game/scene.rml` is made of. Each one answers a rule in [the game contract](game-contract.md). Copy them and change the ids, names, and numbers.

For RML itself, ask the CLI: `rive docs data`, `rive docs state-machines`, `rive docs semantics`, `rive docs gotchas`, and `rive schema <Type>`.

## Contents

- [The view model](#the-view-model)
- [A control players can reach](#a-control-players-can-reach)
- [Scoring with a cap](#scoring-with-a-cap)
- [The gate](#the-gate)
- [A target that works once](#a-target-that-works-once)
- [One writer for completed](#one-writer-for-completed)
- [Ways to finish](#ways-to-finish)
- [Drawing the score and the time](#drawing-the-score-and-the-time)
- [Showing that the result arrived](#showing-that-the-result-arrived)
- [A clock of the game's own](#a-clock-of-the-games-own)
- [Driving it from the command line](#driving-it-from-the-command-line)

## The view model

One enum, one view model, one default instance. The artboard names both the view model and the instance.

```xml
<DataEnumCustom name="RoundPhase" id="0:101">
  <DataEnumValue key="ready" value="ready" id="0:102" />
  <DataEnumValue key="active" value="active" id="0:103" />
  <DataEnumValue key="paused" value="paused" id="0:104" />
  <DataEnumValue key="locked" value="locked" id="0:105" />
  <DataEnumValue key="results" value="results" id="0:106" />
</DataEnumCustom>

<ViewModel name="TapChallenge" id="0:40" defaultInstanceId="0:41">
  <ViewModelPropertyNumber name="score" id="0:110" />
  <ViewModelPropertyBoolean name="completed" id="0:111" />
  <ViewModelPropertyEnumCustom name="phase" id="0:112" enumId="0:101" />
  <ViewModelPropertyBoolean name="submissionAcknowledged" id="0:113" />
  <ViewModelPropertyNumber name="remainingSeconds" id="0:114" />
  <ViewModelInstance name="Default" exports="true" id="0:41">
    <ViewModelInstanceNumber viewModelPropertyId="0:110" propertyValue="0" />
    <ViewModelInstanceBoolean viewModelPropertyId="0:111" propertyValue="false" />
    <ViewModelInstanceEnum viewModelPropertyId="0:112" propertyValue="0:103" />
    <ViewModelInstanceBoolean viewModelPropertyId="0:113" propertyValue="false" />
    <ViewModelInstanceNumber viewModelPropertyId="0:114" propertyValue="30" />
  </ViewModelInstance>
</ViewModel>

<Artboard name="TapChallenge" id="0:200" width="1280" height="720"
          viewModelId="0:40" viewModelInstanceId="0:41"
          styleId="0:201" defaultStateMachineId="0:300">
```

- The enum value keys are what Discera matches. Spell them exactly.
- An enum is exported only when a view model property uses it.
- The default `phase` is `active` and the default `remainingSeconds` is 30, so the game is playable in the Rive preview window. Discera overwrites both before the first frame, so these defaults never reach a player.
- `completed` must default to `false`.
- A bind's `sourcePathIds` is the view model id, a hyphen, and the property id: `0:40-0:110` is `score`.

## A control players can reach

A control is an invisible hit area with a semantic label, plus a listener that fires on a click and on a semantic tap. The label turns it into a real button for keyboard and screen-reader players.

```xml
<Shape name="Tap target" id="0:220" x="400" y="380">
  <Ellipse originX="0.5" originY="0.5" width="340" height="340" />
  <Fill>
    <SolidColor colorValue="00FFFFFF" />
  </Fill>
  <SemanticData id="0:221" role="button" label="Tap" />
</Shape>
```

```xml
<StateMachineListener targetId="0:220" name="Tap" id="0:301">
  <ListenerInputType listenerTypeValue="click" />
  <ListenerInputTypeSemantic listenerTypeValue="semanticAction">
    <SemanticInput actionType="tap" />
  </ListenerInputTypeSemantic>
  <!-- actions go here -->
</StateMachineListener>
```

- The listener's `targetId` must be the node that directly holds the `SemanticData`.
- A fully transparent fill is still hit-testable, which is what makes it a hit area.
- Keep the artwork in separate shapes. The gate then moves only the hit areas, and the picture stays put.
- Labels are read aloud and cannot follow the Run's language, so keep them to one plain word.
- Give every control its own label, such as a colour or a number. Two controls with one label cannot be told apart by a screen reader or by `--play`.

## Scoring with a cap

A listener action that reads `score`, runs it through a converter, and writes it back. The formula is `min(1000, score + 50)`.

```xml
<DataConverterFormula name="Add a tap" id="0:120">
  <FormulaTokenFunction functionType="min" />
  <FormulaTokenValue operationValue="1000" />
  <FormulaTokenArgumentSeparator />
  <FormulaTokenParenthesisOpen />
  <FormulaTokenInput />
  <FormulaTokenOperation operationType="add" />
  <FormulaTokenValue operationValue="50" />
  <FormulaTokenParenthesisClose />
  <FormulaTokenParenthesisClose />
</DataConverterFormula>
```

```xml
<ListenerViewModelChange fromViewModelProperty="true" fromDataBindId="0:302">
  <BindablePropertyNumber>
    <DataBindContext propertyKey="636" sourcePathIds="0:40-0:110" id="0:302" converterId="0:120" />
    <DataBindContext propertyKey="636" sourcePathIds="0:40-0:110" direction="true" />
  </BindablePropertyNumber>
</ListenerViewModelChange>
```

- The first bind reads through the converter; the second, with `direction="true"`, writes. Without `direction="true"` nothing is written and nothing reports it.
- The cap belongs in the file. Discera rejects a score above the item's highest valid score; it does not cap it.
- Keep every step a whole number. For a computed score, wrap the formula in `round`.
- A value a listener writes is visible to the next listener only after a frame has passed.

## The gate

A state machine layer with two one-frame poses. `Playing` puts the hit areas on the artboard and shows their labels. `Waiting` moves them far away, hides their labels, and shows a dim overlay.

```xml
<LinearAnimation name="Waiting" id="0:401" duration="1">
  <KeyedObject objectId="0:220">
    <KeyedProperty propertyKey="13">
      <KeyFrameDouble frame="0" value="-10000" interpolationType="hold" />
    </KeyedProperty>
  </KeyedObject>
  <KeyedObject objectId="0:221">
    <KeyedProperty propertyKey="1004">
      <KeyFrameBool frame="0" value="true" interpolationType="hold" />
    </KeyedProperty>
  </KeyedObject>
  <!-- the overlay's opacity (propertyKey 18) goes to 1 here -->
</LinearAnimation>
```

The layer enters `Playing` only when `phase` equals `active` and `completed` is false, and leaves it when either stops being true:

```xml
<StateTransition stateToId="0:311">
  <TransitionViewModelCondition opValue="equal">
    <TransitionPropertyViewModelComparator>
      <BindablePropertyEnum>
        <DataBindContext propertyKey="637" sourcePathIds="0:40-0:112" />
      </BindablePropertyEnum>
    </TransitionPropertyViewModelComparator>
    <TransitionValueEnumComparator value="0:103" />
  </TransitionViewModelCondition>
  <TransitionViewModelCondition opValue="equal">
    <TransitionPropertyViewModelComparator>
      <BindablePropertyBoolean>
        <DataBindContext propertyKey="634" sourcePathIds="0:40-0:111" />
      </BindablePropertyBoolean>
    </TransitionPropertyViewModelComparator>
    <TransitionValueBooleanComparator value="false" />
  </TransitionViewModelCondition>
</StateTransition>
```

- Property key 13 is `x`, 18 is `opacity`, and 1004 is the semantic `isHidden` state. `rive schema <Type>` lists the keys.
- Moving a hit area off the artboard is the reliable way to switch it off. Opacity 0 and a shape drawn on top do not stop a click.
- An enum comparison names the enum value by its id, `0:103` for `active`.
- The `EntryState` needs both transitions: to `Playing` under the conditions, and an unconditional one to `Waiting` after it.
- Use `hold` keys for poses, so no half state is ever drawn.
- Let only one layer key any one property. When two layers key the same property, the later layer wins and the earlier one silently does nothing.

## A target that works once

A balloon that pops, a card that flips, a door that opens: a target the player may use one time. The gate alone cannot do this, because it treats all controls alike.

- Give each target a private boolean, such as `_redPopped`, false by default.
- Its listener does two things: the score action, and a second `ListenerViewModelChange` that writes `true` into that boolean.
- Give each target its own layer with three one-frame poses. **Open** puts the hit area on the artboard and shows its label and artwork. **Waiting** moves the hit area away and hides the label, but keeps the artwork. **Used** moves the hit area away, hides the label, and hides the artwork.
- The layer goes to **Used** whenever the boolean is true, to **Open** while `phase` is `active`, `completed` is false, and the boolean is false, and to **Waiting** otherwise.
- The shared gate then keys only what no target layer keys, such as the dimming overlay.

Finish the game when every boolean is true, with one transition that carries a condition per target, or when the score reaches its maximum.

Prove that a target cannot score twice. A second semantic tap must fail because the control is gone, and a second click on the same spot must change nothing. Here the red target sits at 250, 290:

```bash
rive my-game --quiet --data-dump=- --data-dump-filter=score --data=phase=active --advance=2 \
  --semantic-action=tap@Red --advance=2 --pointer=click@250,290 --advance=2
```

## One writer for completed

Give `completed` exactly one writer. Two writers can undo each other, and `completed` must never fall back to false.

The starter keys a custom property and binds it into `completed`:

```xml
<CustomPropertyGroup name="Finish flag" id="0:250">
  <CustomPropertyBoolean name="finished" id="0:251" propertyValue="false">
    <DataBindContext propertyKey="245" sourcePathIds="0:40-0:111" direction="true" />
  </CustomPropertyBoolean>
</CustomPropertyGroup>
```

A `Finish` layer has two states. `Unfinished` keys `finished` to false; `Finished` keys it to true. There is no transition out of `Finished`, so the flag is durable. Every way of ending the game is a transition from `Unfinished` to `Finished`.

A control that ends the game, such as a Done button, sets a private boolean like `_done` from its listener. The layer reacts to that boolean. The listener never touches `completed` itself.

## Ways to finish

Each is a transition into `Finished`. All of them include the condition that `phase` equals `active`.

Reaching a goal:

```xml
<TransitionViewModelCondition opValue="greaterThanOrEqual">
  <TransitionPropertyViewModelComparator>
    <BindablePropertyNumber>
      <DataBindContext propertyKey="636" sourcePathIds="0:40-0:110" />
    </BindablePropertyNumber>
  </TransitionPropertyViewModelComparator>
  <TransitionValueNumberComparator value="1000" />
</TransitionViewModelCondition>
```

A last call, three seconds before time runs out. It needs two conditions on `remainingSeconds`: at most 3, and above 0.

```xml
<TransitionViewModelCondition opValue="lessThanOrEqual">
  <TransitionPropertyViewModelComparator>
    <BindablePropertyNumber>
      <DataBindContext propertyKey="636" sourcePathIds="0:40-0:114" />
    </BindablePropertyNumber>
  </TransitionPropertyViewModelComparator>
  <TransitionValueNumberComparator value="3" />
</TransitionViewModelCondition>
<TransitionViewModelCondition opValue="greaterThan">
  <TransitionPropertyViewModelComparator>
    <BindablePropertyNumber>
      <DataBindContext propertyKey="636" sourcePathIds="0:40-0:114" />
    </BindablePropertyNumber>
  </TransitionPropertyViewModelComparator>
  <TransitionValueNumberComparator value="0" />
</TransitionViewModelCondition>
```

- The last call banks whatever the player has when 3 seconds remain. That leaves time for the score to reach Discera.
- The "above 0" condition keeps a file whose clock was never set from finishing at once.
- A last call needs `remainingSeconds` bound. With the standard name, Discera binds it without being asked.

## Drawing the score and the time

Bind a bar's width to a number through a range mapper. The bind sits inside the `Rectangle` and drives its `width` (property key 20), so round ends keep their shape; scaling the whole shape would squash them. The rectangle's origin is its left edge, so it grows rightwards.

```xml
<DataConverterRangeMapper name="Score to bar" id="0:121" minInput="0" maxInput="1000"
                          minOutput="0" maxOutput="480" clampLower="true" clampUpper="true" />

<Shape name="Score bar" id="0:240" x="700" y="300">
  <Rectangle originX="0" originY="0.5" width="480" height="36" cornerRadiusTL="18" cornerRadiusTR="18"
             cornerRadiusBL="18" cornerRadiusBR="18">
    <DataBindContext propertyKey="20" sourcePathIds="0:40-0:110" converterId="0:121" />
  </Rectangle>
  <Fill>
    <SolidColor colorValue="FFFBBF24" />
  </Fill>
</Shape>
```

- Set the time bar's `maxInput` to the time limit the host will give the game.
- Showing digits needs an embedded font or digits drawn as shapes. A bar, a dial, or a row of lights needs neither and reads in every language.
- The first shape declared in an artboard draws on top. Declare the score above any dimming overlay, so a finished player can still read it.

## Showing that the result arrived

A two-state layer on `submissionAcknowledged`: one pose hides a check mark, the other shows it. Discera sets the property to true once it has accepted the score. The starter game's `Result received` layer is the whole pattern.

## A clock of the game's own

Use Discera's clock when you can. `remainingSeconds` already follows the round, stops while the Run is paused, and is the same for every player. A game that lasts the whole time limit needs only a time bar and the last call above.

A game with its own length, such as ten seconds that start with the first tap, needs a clock inside the file. Build it as a nested artboard, not as a state:

- The nested artboard holds one animation as long as the game. Its last frame keys a custom boolean to true, and that boolean is bound into `completed` with `direction="true"`, as in [one writer for completed](#one-writer-for-completed).
- The main artboard places it with a `NestedArtboard` that holds a `NestedSimpleAnimation`, and binds that animation's `isPlaying` to a private boolean such as `_running`.
- A layer sets `_running` to true only while `phase` is `active` and the game is unfinished.

A nested animation that stops playing keeps its place, so pausing the Run freezes the clock. A clock built as a state starts again from zero each time the state is entered. Discera's built-in Tap Sprint example works this way. The starter game does not include it, so read `rive docs data` on nested artboards before building one, and prove it with `--play tap@Tap wait:11s`.

## Driving it from the command line

The CLI can play the file with no window, which is what the check script does:

```bash
# Read the data after two taps and Done, while the phase is active.
rive my-game --quiet --data-dump=- --data=phase=active --advance=2 \
  --semantic-action=tap@Tap --advance=2 \
  --semantic-action=tap@Tap --advance=2 \
  --semantic-action=tap@Done --advance=3

# The same inputs must change nothing while the phase is ready.
rive my-game --quiet --data-dump=- --data=phase=ready --advance=2 \
  --pointer=click@400,380 --advance=2

# The controls a keyboard user gets.
rive my-game --quiet --semantics=- --data=phase=active --advance=2

# A picture, with data set.
rive my-game --screenshot=shot.png --data=phase=active --data=score=350 --advance=2

# Change data in the middle: one tap, then the clock drops to 3 and the last call fires.
rive my-game --quiet --data-dump=- --data=phase=active --advance=2 \
  --semantic-action=tap@Tap --advance=2 --data=remainingSeconds=3 --advance=2
```

- Follow each input with `--advance=2`. An action lands on the next frame and its effect on the one after.
- A `--data` placed before any input sets a starting value. Placed after one, it changes the value at that point.
- Leave out `--quiet` when a run fails. The reason is in the log it hides.
- A semantic action on a control that is hidden fails the run, which is correct for a locked game. Use `--pointer` to prove that a locked game ignores a click.
- If `--data` seems to change nothing, look for a two-way bind on that property. `rive docs gotchas` explains why.
