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
* 
