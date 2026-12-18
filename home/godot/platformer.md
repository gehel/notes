# Platformer

* Create folders
  * assets
  * scenes
  * scripts
* copy assets
* Create 2D node, named "Game"
* Save
* Play -> Select current
* Create new scene
* Create new node CharacterBody2D
* Create node AnimatedSprite2D
* New Sprint Frames
* Add frames 8x8 grid
* Add idle
* project -> settings -> rendering -> textures: filter: Nearest
* Select Sprite, play animation
* 10 FPS
* rename animation: idle
* autoplay
* move up to the line
* warning no shape
* add node CollisionShape2D
* Shape: CircleShape2D
* resize and drag
* Rename: Player
* Save
* Game Scene
* Drag player to scene (from FileSystem)
* Add node: Camera2D
* Zoom: 4x4
* Drag Camera
* Play
* Player scene
* Add script, in scripts folder
* Play
* Game scene
* Add node: StaticBody2D
* Add node: CollisionShape2D
* Shape: World BoundaryShape2D
* Select StaticBody, move
* play
* Script
* SPEED: 130, JUMP_VELOCITY: -300
* Remove collider (ground)
* Add node: TileMap
* New Tile Set
* TileSet: drag world_tileset
* Re-tile the palm tree
* Tile map: paint!
* Play
* Tile Set
* Physics layer
* Paint tiles
* Play
* Drag camera to player
* Position smoothing
* Play
* New scene
* New node: AnimatableBody2D
* New node: Sprite2D
* Drag texture platforms.png
* Region: on
* Edit regions
* Pixel snap
* Add node: CollisionShape2D
* Shape: RectableShape
* Rename top node: Platform
* Game: drag platform
* Play
* Platform: collision -> one way collision
* Play
* Player: z-index -> CanvasItem -> Z Index: 5
* Game: drag new platform
* New node: AnimationPlayer
* New animation: move
* Select platform -> Node2D -> Transform -> position: key
* Move timeline to 1s
* Move platform
* new key frame
* loop
* Auto play
* Play

# Pickups
* New scene
* New node: Area2D
* New node: AnimatedSprite2D
* Sprite frames: coin H:12 V:1
* FPS: 10
* Autoplay
* CollisionShape2D: circle
* Rename area
* Add to game, Ctrl-D to duplicate
* Coin scene: add script: Default
* _ready():  print("I'm a coin.")
* remove all functions
* Signals:
* Area2D node: click "node" (on the right)
* body_entered signal: double click -> connect
* print("+1 coin")
* check interaction with platforms
* Player: collision -> layer -> 2
* Coin: collision -> mask -> 2
* remove from scene
* `queue_free()`

# Dying
* limit camera
* camera -> limit -> ruler tool
* smoothing

## Kill zone
* New scene
* Area2D node
* Collision mask 2
* rename kill zone
* In game, drag in
* add CollisionShape2D
* WorldBoundaryShape
* KillZone scene
* Add script: Object Empty
* Node -> signals -> body_entered
* print("you died!")
* New node: Timer
* wait .6 seconds, one shot
* Ctrl-drag timer to script
* timer.start()
* Timer -> node -> signals -> connect
* code: get_tree().reload_current_scene()

# World Building 2.0
* Organize nodes
* TileMap -> layers -> add layer (mid + background), background goes on top
* rectangle tool

# Enemy
* New scene
* Node2D
* AnimatedSprite2D
* Load sprites
* auto play, FPS: 10
* Add scene KillZone
* CollisionShape2D: rectangle
* Scene slime
* Add script: Default
* Remove _ready() function
* Game loop concepts
* position.x += 1
* play
* concept: delta
* position.x += 60 * delta
* const SPEED = 60
* var direction = 1 (or -1)
* direction * SPEED * delta
* new node: Raycast2D
* rename RaycastRight
* Ctrl-D: left
* Drag on script
* ```
  if raycast_right.is_colliding():
    direction = -1
  if raycast_left.is_colliding():
    direction = 1

* get reference to AnimatedSpirte2D
* ```
  if raycast_right.is_colliding():
    direction = -1
    animated_sprite.flip_h = true
  if raycast_left.is_colliding():
    direction = 1
    animated_sprite.flip_h = false

# Dying 2.0
* KillZone
* Engine.time_scale = 0.5
* back to 1.0 in timer
* body.get_node("CollisionShape2D").queue_free()

# Player 2.0
* _physics_process: concept, fixed rate
* Actions: concepts
* Project -> Project Settings -> Input Map
* Add actions: jump, move_left, move_right
* "+" bind keys
* replace actions in script
* Add ref to AnimatedSprite2D
* direction is -1, 0, 1
```
if direction > 0:
  animated_sprite.flip_h = false
elif direction < 0:
  animated_sprite.flip_h = true
```
* Player: add animations: run, jump
* add sprite frames, FPS: 10
* In script:
```
if direction == 0:
  animated_sprite.play("idle")
else:
  animated_sprite.play("run")
```
* jump
```
if is_on_floor():
  ...
else:
  .play("jump")
```

# Text
* In Game
* Add node: Label
* Control -> Theme Overrides -> Fonts
* Drag font
* Font Size: 8pt
* Color

# Score
* New node: Game Manager, at the top
* Add script: empty
* var score = 0
```
func add_point():
  score += 1
  print(score)
```

* In coin script
* Right click Game Manager: access as unique name
* replace print with game_manager.add_point()
* Add label "You collected X coins"
* Rename, move in GameManager
* add_point():
* score_label.text = "You collected " + str(score) + " coins."

# Audio
* Add node: AudioStreamPlayer2D
* Rename: music
* auto play
* double click track: loop, re-import
* Audio tab at the bottom
* Add Bus (Music, SFX)
* Move Music to scene folder
* remove from game
* Project -> Project settings -> Autoload -> music scene
* Coin scene
* Add AudioStreamPlayer
* Rename: PickupSound
* Drag coin sound
* Add animation player
* new track: pickup
* key: visible
* AnimatedSprite: key: visible
* PickupSound: key: playing (modify in track)
* move keys to 0s
* Add track: function call -> coin.queue_free()
* in _on_body_entered(): animation_player.play("pickup")

# Exports
* Editor -> Manage export templates -> Download and Install
* Project -> Export
* Add platform