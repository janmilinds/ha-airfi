# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.4.1](https://github.com/janmilinds/ha-airfi/compare/v2.4.0...v2.4.1) (2027-01-02)


### 🐛 Fixed

* **diagnostics:** include the measured pressures on register map 3.6 ([#260](https://github.com/janmilinds/ha-airfi/issues/260)) ([21e4221](https://github.com/janmilinds/ha-airfi/commit/21e4221567434312d21e5642382e27136e4cfdfb))
* **fan:** set and show the right speed when away mode ends ([#263](https://github.com/janmilinds/ha-airfi/issues/263)) ([627b4bc](https://github.com/janmilinds/ha-airfi/commit/627b4bc7d25e37caeeb81ff599f7314b7287564c))


### 📦 Updated dependencies

* **frontend:** update lit to 3.3.3 ([31ed102](https://github.com/janmilinds/ha-airfi/commit/31ed102dc0fc3a9e60431199bd1e600e7304c358))

## [2.4.0](https://github.com/janmilinds/ha-airfi/compare/v2.3.0...v2.4.0) (2026-12-29)


### 🎉 What's new

* **binary_sensor:** show why the ventilation has stopped ([b2cf16a](https://github.com/janmilinds/ha-airfi/commit/b2cf16a6da0978b418b10d8ce7da0f59f0ce437d))
* **button:** add buttons that activate and release the unit's emergency stop ([#240](https://github.com/janmilinds/ha-airfi/issues/240)) ([e1d365c](https://github.com/janmilinds/ha-airfi/commit/e1d365c5363c431f695559a215c3ec1575476fa5))
* **frontend:** show the card's speeds, boost times and sensor values ([9dcf689](https://github.com/janmilinds/ha-airfi/commit/9dcf689bccf0c17e3eb7e7477f1efa07339f09d2))
* **frontend:** show the end of a boost on the card as the time left ([9dcf689](https://github.com/janmilinds/ha-airfi/commit/9dcf689bccf0c17e3eb7e7477f1efa07339f09d2))
* **frontend:** show the readings in the middle of the card with icons instead of names ([#228](https://github.com/janmilinds/ha-airfi/issues/228)) ([9dcf689](https://github.com/janmilinds/ha-airfi/commit/9dcf689bccf0c17e3eb7e7477f1efa07339f09d2))
* **number:** add the bypass extract air threshold ([#213](https://github.com/janmilinds/ha-airfi/issues/213)) ([d4b4f51](https://github.com/janmilinds/ha-airfi/commit/d4b4f5199a3b94517c76b27b8bc643a606b06e9f))
* **number:** add the bypass outdoor air threshold and adjustment delay ([#214](https://github.com/janmilinds/ha-airfi/issues/214)) ([31811a1](https://github.com/janmilinds/ha-airfi/commit/31811a145717febe9cbf4a7808c9651810ca107b))
* **switch:** show whether boosted cooling is on in its icon ([d4b4f51](https://github.com/janmilinds/ha-airfi/commit/d4b4f5199a3b94517c76b27b8bc643a606b06e9f))


### 🐛 Fixed

* **button:** create Stop ventilation only where the unit accepts it ([#232](https://github.com/janmilinds/ha-airfi/issues/232)) ([6e22aa4](https://github.com/janmilinds/ha-airfi/commit/6e22aa42a6f2053e158a4c3d225e90e91c241cc5))
* **config-flow:** add a unit that moved since it was offered, and catch a wrong serial number ([#248](https://github.com/janmilinds/ha-airfi/issues/248)) ([1872809](https://github.com/janmilinds/ha-airfi/commit/18728094b204d6aeec61fd85f3a62783a2d021a5))
* **config-flow:** drop spaces around a typed address ([1872809](https://github.com/janmilinds/ha-airfi/commit/18728094b204d6aeec61fd85f3a62783a2d021a5))
* **config-flow:** refuse a new serial number for a unit already set up ([1872809](https://github.com/janmilinds/ha-airfi/commit/18728094b204d6aeec61fd85f3a62783a2d021a5))
* **coordinator:** count only time without a response towards the issue about an unreachable unit ([efea93b](https://github.com/janmilinds/ha-airfi/commit/efea93bcfb861a01df83a218e514dc7fff67e274))
* **coordinator:** name a stop by the fire alarm or the emergency stop circuit ([#239](https://github.com/janmilinds/ha-airfi/issues/239)) ([499562d](https://github.com/janmilinds/ha-airfi/commit/499562dcd7180028608c2be7e37980908d6ee12e))
* **coordinator:** offer the boost from register map 2.8 ([#221](https://github.com/janmilinds/ha-airfi/issues/221)) ([095588e](https://github.com/janmilinds/ha-airfi/commit/095588eef32312c3e905b55827b2fc44333aa0d4))
* **coordinator:** raise no issue about unsupported software when the unit reports no version ([efea93b](https://github.com/janmilinds/ha-airfi/commit/efea93bcfb861a01df83a218e514dc7fff67e274))
* **coordinator:** show a written value until a poll that started after the write reports it ([#238](https://github.com/janmilinds/ha-airfi/issues/238)) ([1e4a97f](https://github.com/janmilinds/ha-airfi/commit/1e4a97faad5fec82331f5976587f44983a057318))
* **frontend:** dim the panel card's speed and boost columns while their keys are disabled ([e66e58a](https://github.com/janmilinds/ha-airfi/commit/e66e58a08e58b1d2f0f09efd182f7ca6d19aa5e9))
* **frontend:** keep a carbon dioxide sensor when the panel card's unit is changed ([#241](https://github.com/janmilinds/ha-airfi/issues/241)) ([e66e58a](https://github.com/janmilinds/ha-airfi/commit/e66e58a08e58b1d2f0f09efd182f7ca6d19aa5e9))
* **frontend:** name the same stop cause on the panel card as in the repair ([#251](https://github.com/janmilinds/ha-airfi/issues/251)) ([b2cf16a](https://github.com/janmilinds/ha-airfi/commit/b2cf16a6da0978b418b10d8ce7da0f59f0ce437d))
* **frontend:** say that the unit is unavailable in the panel card's notices ([e66e58a](https://github.com/janmilinds/ha-airfi/commit/e66e58a08e58b1d2f0f09efd182f7ca6d19aa5e9))
* **frontend:** say when the panel card's Ventilation entity is missing or disabled ([e66e58a](https://github.com/janmilinds/ha-airfi/commit/e66e58a08e58b1d2f0f09efd182f7ca6d19aa5e9))
* **frontend:** show readings written as entity IDs in the panel card's editor ([e66e58a](https://github.com/janmilinds/ha-airfi/commit/e66e58a08e58b1d2f0f09efd182f7ca6d19aa5e9))
* keep the entities available when the integration's entry is renamed ([#245](https://github.com/janmilinds/ha-airfi/issues/245)) ([efea93b](https://github.com/janmilinds/ha-airfi/commit/efea93bcfb861a01df83a218e514dc7fff67e274))
* **repairs:** name a fan fault that comes soon after a freeze ([b2cf16a](https://github.com/janmilinds/ha-airfi/commit/b2cf16a6da0978b418b10d8ce7da0f59f0ce437d))
* **repairs:** offer a Fix that releases an emergency stop no alarm explains ([499562d](https://github.com/janmilinds/ha-airfi/commit/499562dcd7180028608c2be7e37980908d6ee12e))
* **repairs:** show the issue for the fire risk alarm and the emergency stop within about 20 seconds ([499562d](https://github.com/janmilinds/ha-airfi/commit/499562dcd7180028608c2be7e37980908d6ee12e))
* **translations:** name the firmware an unsupported unit needs in its repair ([6bd39be](https://github.com/janmilinds/ha-airfi/commit/6bd39be7468e8dc10d0f4d74af9bb37e5e1bcb90))

## [2.3.0](https://github.com/janmilinds/ha-airfi/compare/v2.2.0...v2.3.0) (2026-12-21)


### 🎉 What's new

* **binary_sensor:** show when the cooker hood damper is open ([#207](https://github.com/janmilinds/ha-airfi/issues/207)) ([03d25f7](https://github.com/janmilinds/ha-airfi/commit/03d25f7ac4415e5557ac11f6cd79e3044c17f9b3))
* **number:** add the supply air away and minimum temperature settings ([eb13950](https://github.com/janmilinds/ha-airfi/commit/eb13950a234f518304bb0623c5772fb70b5992a0))
* **sensor:** add the supply air after heat recovery and water coil temperatures ([#194](https://github.com/janmilinds/ha-airfi/issues/194)) ([efcdcc5](https://github.com/janmilinds/ha-airfi/commit/efcdcc5b8e402cada92cd4b787a4301e5a3481c9))
* **update:** offer only firmware made for the unit's model ([ed44318](https://github.com/janmilinds/ha-airfi/commit/ed443182c1254e214646bc21928b4b2c27e62588))
* **update:** show what a new firmware changes ([#203](https://github.com/janmilinds/ha-airfi/issues/203)) ([ed44318](https://github.com/janmilinds/ha-airfi/commit/ed443182c1254e214646bc21928b4b2c27e62588))


### 🐛 Fixed

* **fan:** skip writes the unit is known to have, and keep a new speed until a poll reports it ([#195](https://github.com/janmilinds/ha-airfi/issues/195)) ([f1db6ae](https://github.com/janmilinds/ha-airfi/commit/f1db6aeec1d94b52de7e8132094dc4126a0adb17))
* **frontend:** step the card's speed, boost and away keys from the last press, not the last reading ([#209](https://github.com/janmilinds/ha-airfi/issues/209)) ([71b825a](https://github.com/janmilinds/ha-airfi/commit/71b825a8ae1d8738bf685694815953494f51f6a9))
* name the temperature sensors and the supply air temperature setting apart ([#188](https://github.com/janmilinds/ha-airfi/issues/188)) ([f202899](https://github.com/janmilinds/ha-airfi/commit/f20289901d22eff11066bc402ae2820e60f222e9))
* **number:** align the supply air temperature setting's range with the unit ([#190](https://github.com/janmilinds/ha-airfi/issues/190)) ([0f7ccea](https://github.com/janmilinds/ha-airfi/commit/0f7ccea16b729f4c93a9a865172003d9b2023c5d))
* **number:** stop setting the supply air minimum with the supply air temperature setting ([eb13950](https://github.com/janmilinds/ha-airfi/commit/eb13950a234f518304bb0623c5772fb70b5992a0))
* **sensor:** show unknown for a missing outdoor, extract, exhaust or supply air sensor ([#204](https://github.com/janmilinds/ha-airfi/issues/204)) ([58e4b1f](https://github.com/janmilinds/ha-airfi/commit/58e4b1fffc9e1116a9c576c80eb083aa6250aed2))
* **switch:** show boosted cooling as an enabled setting ([#192](https://github.com/janmilinds/ha-airfi/issues/192)) ([07faac4](https://github.com/janmilinds/ha-airfi/commit/07faac4151ffdb2e17829fe2822714ac6e2f90c9))
* **translations:** keep each entity's own icon while it is unavailable ([#193](https://github.com/janmilinds/ha-airfi/issues/193)) ([81d26bc](https://github.com/janmilinds/ha-airfi/commit/81d26bcd8e52082756aa2d3aec28854d9dab9c57))
* **translations:** name boosted cooling "Forcerad kylning" in Swedish ([07faac4](https://github.com/janmilinds/ha-airfi/commit/07faac4151ffdb2e17829fe2822714ac6e2f90c9))

## [2.2.0](https://github.com/janmilinds/ha-airfi/compare/v2.1.0...v2.2.0) (2026-12-17)


### 🎉 What's new

* **binary_sensor:** show the freeze protection alarms on every model, ([002ba64](https://github.com/janmilinds/ha-airfi/commit/002ba6403a7970db5df599c99d48f146c5b9fcd8))
* **binary_sensor:** show the heat recovery bypass and defrost ([#175](https://github.com/janmilinds/ha-airfi/issues/175)) ([2c173a9](https://github.com/janmilinds/ha-airfi/commit/2c173a98b2897d559297178f7022724c93dbe7bb))
* **binary_sensor:** show the unit's faults, alarms and error codes ([#160](https://github.com/janmilinds/ha-airfi/issues/160)) ([68674f4](https://github.com/janmilinds/ha-airfi/commit/68674f4e5f8b25463b23a39d4d16a12b133eeae4))
* **binary_sensor:** tell whether the ventilation is running ([07534aa](https://github.com/janmilinds/ha-airfi/commit/07534aabe2ab9f5fb8598d7020e77ec24d5bd279))
* **button:** add a control that stops the ventilation ([3c51b00](https://github.com/janmilinds/ha-airfi/commit/3c51b003d1714a0470b2332036e3819f28b8860b))
* **config-flow:** tell units apart by model and serial number in the entry list ([#178](https://github.com/janmilinds/ha-airfi/issues/178)) ([6380cbb](https://github.com/janmilinds/ha-airfi/commit/6380cbbd0d670b71310ae09268c055c8b71bcc59))
* **fan:** show whether the ventilation runs at home, in away mode or stopped ([#172](https://github.com/janmilinds/ha-airfi/issues/172)) ([ab7cf1e](https://github.com/janmilinds/ha-airfi/commit/ab7cf1e0ae931e1ab04b814b97fa3039b930e437))
* **frontend:** dim the panel card's Away key while the fans are stopped ([3c51b00](https://github.com/janmilinds/ha-airfi/commit/3c51b003d1714a0470b2332036e3819f28b8860b))
* **frontend:** name a fault that leaves the fans running on the panel ([007766f](https://github.com/janmilinds/ha-airfi/commit/007766f3f15b0614751f34d035532db4f940c2f1))
* **frontend:** open the panel card's notices from a key in its top corner ([#180](https://github.com/janmilinds/ha-airfi/issues/180)) ([007766f](https://github.com/janmilinds/ha-airfi/commit/007766f3f15b0614751f34d035532db4f940c2f1))
* **frontend:** show a stopped ventilation on the panel card ([07534aa](https://github.com/janmilinds/ha-airfi/commit/07534aabe2ab9f5fb8598d7020e77ec24d5bd279))
* **frontend:** show on the panel card what needs attention ([#165](https://github.com/janmilinds/ha-airfi/issues/165)) ([12fc984](https://github.com/janmilinds/ha-airfi/commit/12fc984aa77cf721187fca7d022f16dcaa123ee5))
* **frontend:** suggest the panel card for the integration's entities ([#168](https://github.com/janmilinds/ha-airfi/issues/168)) ([326e49a](https://github.com/janmilinds/ha-airfi/commit/326e49a58355a7205d97b95e0ad092890d97efeb))
* **repairs:** offer to start the fans again when a command has kept them stopped for 30 minutes ([07534aa](https://github.com/janmilinds/ha-airfi/commit/07534aabe2ab9f5fb8598d7020e77ec24d5bd279))
* **repairs:** say why the ventilation stopped when no command stopped it ([#174](https://github.com/janmilinds/ha-airfi/issues/174)) ([6ed3656](https://github.com/janmilinds/ha-airfi/commit/6ed365621757321660cd66ccc1c0753455e8c110))
* **sensor:** show the carbon dioxide reading and the CO2 boost settings ([#176](https://github.com/janmilinds/ha-airfi/issues/176)) ([7905cab](https://github.com/janmilinds/ha-airfi/commit/7905cab82d99251022a72fc5a471037dd2b6be71))
* **sensor:** show the ventilation speed and each fan's output and rotation speed ([#159](https://github.com/janmilinds/ha-airfi/issues/159)) ([8123e34](https://github.com/janmilinds/ha-airfi/commit/8123e345ed9e6e4cd349c91833132ac16f8ce17a))
* show and reset the filter change reminder ([#164](https://github.com/janmilinds/ha-airfi/issues/164)) ([451573d](https://github.com/janmilinds/ha-airfi/commit/451573d61406c213682c9722f6b6b5736b5fd6c9))
* **update:** show when a new firmware is available for the unit ([#161](https://github.com/janmilinds/ha-airfi/issues/161)) ([b4a4763](https://github.com/janmilinds/ha-airfi/commit/b4a4763c28d667ac3d775a3f6b680e3714a36214))


### 🐛 Fixed

* **coordinator:** pick up a new register map after a firmware update ([#179](https://github.com/janmilinds/ha-airfi/issues/179)) ([b27968f](https://github.com/janmilinds/ha-airfi/commit/b27968f0e12412c90dc3c49392426945fa7dd093))
* **fan:** keep a stop when the ventilation is turned off ([ab7cf1e](https://github.com/janmilinds/ha-airfi/commit/ab7cf1e0ae931e1ab04b814b97fa3039b930e437))
* **fan:** show a speed when away mode is switched off again right away ([12fc984](https://github.com/janmilinds/ha-airfi/commit/12fc984aa77cf721187fca7d022f16dcaa123ee5))
* **fan:** show the ventilation as off while speed 0 stops the fans, and start them at speed 3 when turned on ([3c51b00](https://github.com/janmilinds/ha-airfi/commit/3c51b003d1714a0470b2332036e3819f28b8860b))
* **frontend:** show an unavailable unit on the panel card and keep its note inside the card ([#169](https://github.com/janmilinds/ha-airfi/issues/169)) ([ca75f27](https://github.com/janmilinds/ha-airfi/commit/ca75f27c7f4122804075923efed24b72c4e23328))
* recover when another Modbus client takes over the connection to the unit ([#163](https://github.com/janmilinds/ha-airfi/issues/163)) ([2f757a3](https://github.com/janmilinds/ha-airfi/commit/2f757a32bf2143aecb5ae8f0460bc6d4a41725c0))
* **repairs:** name the freeze protection's causes on units without a water coil ([#181](https://github.com/janmilinds/ha-airfi/issues/181)) ([002ba64](https://github.com/janmilinds/ha-airfi/commit/002ba6403a7970db5df599c99d48f146c5b9fcd8))


### ⚡ More reliable

* **coordinator:** take a moved unit's address from the discovery listener alone ([#157](https://github.com/janmilinds/ha-airfi/issues/157)) ([9805e7c](https://github.com/janmilinds/ha-airfi/commit/9805e7ca371c9045470517e05a0073c87652108d))

## [2.1.0](https://github.com/janmilinds/ha-airfi/compare/v2.0.0...v2.1.0) (2026-12-12)


### 🎉 What's new

* **frontend:** add a minimal style to the control panel card ([#146](https://github.com/janmilinds/ha-airfi/issues/146)) ([8bff1d3](https://github.com/janmilinds/ha-airfi/commit/8bff1d32eb2e0246bccbc2da76e3a5816ec64099))
* show the model name of ReFit 10 and Arctic units ([#136](https://github.com/janmilinds/ha-airfi/issues/136)) ([dc2188e](https://github.com/janmilinds/ha-airfi/commit/dc2188e1a4631f24339d9206b1d5e49ab3ab64eb))


### 🐛 Fixed

* **config-flow:** say where the serial number and model are shown ([#149](https://github.com/janmilinds/ha-airfi/issues/149)) ([926a3b6](https://github.com/janmilinds/ha-airfi/commit/926a3b6446fe2dd9f2ace2cc4844a00b9ed8b3c6))
* **frontend:** keep the card's slots and readings on the chosen device ([#142](https://github.com/janmilinds/ha-airfi/issues/142)) ([c7d126b](https://github.com/janmilinds/ha-airfi/commit/c7d126b09f45bae962d0838ec8904fce5232877a))
* give each speed, boost and away icon one meaning ([#141](https://github.com/janmilinds/ha-airfi/issues/141)) ([8654c55](https://github.com/janmilinds/ha-airfi/commit/8654c5599389b58daee71b6a70487480d34d66dd))
* **translations:** say what failed and what happens next in error messages ([#151](https://github.com/janmilinds/ha-airfi/issues/151)) ([2775b28](https://github.com/janmilinds/ha-airfi/commit/2775b28e4a4e9d4e224ed23f9aaff8420653262f))
* **translations:** use the Polish manual's terms for air streams and boost ([#150](https://github.com/janmilinds/ha-airfi/issues/150)) ([98e1881](https://github.com/janmilinds/ha-airfi/commit/98e18817b9de3ef4ef4cd8cc2fe7ce39c14a4523))


### ⚡ More reliable

* **api:** run Modbus requests on the event loop instead of a worker thread ([#127](https://github.com/janmilinds/ha-airfi/issues/127)) ([363bb62](https://github.com/janmilinds/ha-airfi/commit/363bb620c2f109e03543eb82fa00e412c0c71c22))

## [2.0.0](https://github.com/janmilinds/ha-airfi/compare/v2.0.0-beta.2...v2.0.0) (2026-11-29)


### ⚠ BREAKING CHANGES

* **binary_sensor:** the Device connection binary sensor is removed; automations can trigger on the unit's entities becoming unavailable instead, and a unit set up with a 2.0.0 beta has the old entity deleted on its next start
* the supply air temperature setting no longer has the supply_air_temperature attribute; read the measured supply air temperature from the Supply air sensor instead

### 🎉 What's new

* add an Airfi control panel dashboard card ([#117](https://github.com/janmilinds/ha-airfi/issues/117)) ([8be5c0f](https://github.com/janmilinds/ha-airfi/commit/8be5c0feb154af7a21bca8eb724b9d7357a7ea9d))
* start a timed ventilation boost ([#115](https://github.com/janmilinds/ha-airfi/issues/115)) ([ebac737](https://github.com/janmilinds/ha-airfi/commit/ebac73712aa3d85a6d21dbc74d74d6aed9d217ce))


### 🐛 Fixed

* **binary_sensor:** remove the connectivity sensor, which never showed a lost connection ([#113](https://github.com/janmilinds/ha-airfi/issues/113)) ([dbee420](https://github.com/janmilinds/ha-airfi/commit/dbee42073a373a382f2a44ff8be85881f753cfbd))
* **config-flow:** name a unit of an unknown model Airfi ([#116](https://github.com/janmilinds/ha-airfi/issues/116)) ([5b17b63](https://github.com/janmilinds/ha-airfi/commit/5b17b63b9dd0d8a1d030905444800bb8228fb019))
* **coordinator:** close the unreachable repair when a reload reaches the unit ([#114](https://github.com/janmilinds/ha-airfi/issues/114)) ([fe93cf5](https://github.com/janmilinds/ha-airfi/commit/fe93cf5aa6c80ed97bbaa97d60e51ed36089e7ec))
* **fan:** show the fan's off state as away mode ([#120](https://github.com/janmilinds/ha-airfi/issues/120)) ([387ee87](https://github.com/janmilinds/ha-airfi/commit/387ee87b718e2e15cb4ff7cb711d2c15fa9584f0))
* remove state attributes that repeat other values or never change ([#111](https://github.com/janmilinds/ha-airfi/issues/111)) ([ebbd962](https://github.com/janmilinds/ha-airfi/commit/ebbd962220083308b1df3a7e88fdd03843d6ae13))


### Documentation

* rewrite the Quality Scale self-assessment and claim Gold ([#119](https://github.com/janmilinds/ha-airfi/issues/119)) ([dce5db8](https://github.com/janmilinds/ha-airfi/commit/dce5db80d3a352b610e837e2417977bd497dca31))

## [2.0.0-beta.2](https://github.com/janmilinds/ha-airfi/compare/v2.0.0-beta.1...v2.0.0-beta.2) (2026-11-28)


### ⚠ BREAKING CHANGES

* **config-flow:** a unit added with 2.0.0-beta.1 no longer loads; remove it and add it again, and it gets its entity IDs back
* units on register map 1.5 are no longer supported; update the unit's software to register map 2.0 or newer

### 🎉 What's new

* **config-flow:** ask for the unit's Modbus ID when it does not answer ([c59d92b](https://github.com/janmilinds/ha-airfi/commit/c59d92b828931c9c71d82bd7a85fa2a54a1332f3))
* require Airfi register map 2.0 or newer ([ef05a61](https://github.com/janmilinds/ha-airfi/commit/ef05a61f39ee2e66b2457e2eccb9f2bb0c042a9f))


### 🐛 Fixed

* **translations:** show the message after a successful reconfigure in Finnish and Polish ([c59d92b](https://github.com/janmilinds/ha-airfi/commit/c59d92b828931c9c71d82bd7a85fa2a54a1332f3))

## [2.0.0-beta.1](https://github.com/janmilinds/ha-airfi/compare/v1.2.1...v2.0.0-beta.1) (2026-11-27)


### ⚠ BREAKING CHANGES

* **manifest:** the Marketplace cannot update from 1.x: delete every unit, uninstall Airfi and download it again, then add each unit again with the same name; see "Moving from version 1.x" in the README
* **entity:** entities and the device are identified by the unit's serial number instead of the entry; this takes effect with the move to the new domain, where every unit is added again
* the update interval option is gone and every unit is read every 10 seconds; to read it on your own schedule, turn off polling in the entry's system options and refresh the unit from an automation

### 🎉 What's new

* **config-flow:** ask for a name in manual setup and key the unit by its announced serial ([e9e4266](https://github.com/janmilinds/ha-airfi/commit/e9e4266e9d023f5cbefc80a73fac70ffbae8f540))
* **config-flow:** discover Airfi units automatically ([1cc4a16](https://github.com/janmilinds/ha-airfi/commit/1cc4a169ebe8f7f1a64391635d77c8ae3478cbd8))
* **entity:** key entities and the device by the unit's serial number ([8efcf18](https://github.com/janmilinds/ha-airfi/commit/8efcf18ce787a9d064f83a65ee553098c04773c7))
* **manifest:** install into its own domain, airfi_home ([ff804b3](https://github.com/janmilinds/ha-airfi/commit/ff804b3dd67ba032948c54c33aeb7527c54bd64a))
* poll the unit at a fixed interval ([113ff36](https://github.com/janmilinds/ha-airfi/commit/113ff360b50a2338b06360fa7b1a4e81ac110511))


### 🐛 Fixed

* **config-flow:** check a unit's serial number before storing its address ([6cc0e63](https://github.com/janmilinds/ha-airfi/commit/6cc0e637a3dfb44592ea741c38f4b7c665bb97d1))


## [1.2.1](https://github.com/janmilinds/ha-airfi/compare/v1.2.0...v1.2.1) (2026-11-27)


### 🐛 Fixed

* **config-flow:** add the confirmed unit when several are found ([1cf1521](https://github.com/janmilinds/ha-airfi/commit/1cf1521f03eb81eb8bd4430c483c16567929b957))
* **config-flow:** show the unit on the confirm form after a failed check ([f75c966](https://github.com/janmilinds/ha-airfi/commit/f75c966705593aac47bde443c84ff9e4d56a6f7f))

## [1.2.0](https://github.com/janmilinds/ha-airfi/compare/v1.1.0...v1.2.0) (2026-11-26)


### 🎉 What's new

* **diagnostics:** include the raw register values ([d98c348](https://github.com/janmilinds/ha-airfi/commit/d98c348c63570e44fde582d5b0176e2ae66506c1))


### 🐛 Fixed

* **api:** count a write the unit never answers as unreachable ([ff52f54](https://github.com/janmilinds/ha-airfi/commit/ff52f54ce0b5c89fd7f27708091daefb9a97102b))
* **api:** free a waiting thread as soon as its request is abandoned ([e90decc](https://github.com/janmilinds/ha-airfi/commit/e90decc33c9d2ef7c3cb3b66743c3811621fece3))
* **api:** keep a timed-out request from overlapping the next one ([80d0e98](https://github.com/janmilinds/ha-airfi/commit/80d0e985b8b2429d8723c6f206b5f61b5a88caad))
* **api:** serialize Modbus access to the device ([9d3b578](https://github.com/janmilinds/ha-airfi/commit/9d3b578234d6e4ad167da1f6e92d6409e268159a))
* **api:** share the connection lock between clients for the same unit ([1b1edde](https://github.com/janmilinds/ha-airfi/commit/1b1edde8c3f0fb1f3c27cb778cf5be18194a1f01))
* **config-flow:** describe every setup field ([31779ee](https://github.com/janmilinds/ha-airfi/commit/31779eeab5b0c8733d53691395ce8cce72d3a6c7))
* **config-flow:** keep the setup help true when the search cannot reach the device ([bc1c3ba](https://github.com/janmilinds/ha-airfi/commit/bc1c3bac79b53c2ac8f10d05aa639edff119200c))
* **config-flow:** name the search option for what it does ([a5d871a](https://github.com/janmilinds/ha-airfi/commit/a5d871acf25f28ac589f00f94cb298275c7944a3))
* **config-flow:** say the model forms the device name and entity IDs ([ff4a272](https://github.com/janmilinds/ha-airfi/commit/ff4a272c5b60f18aff4c1cc69c3339685dca281d))
* **config-flow:** say the serial must match and explain the extra list entries ([185256b](https://github.com/janmilinds/ha-airfi/commit/185256b93666ee0fe48a690ce3387fab393e1c78))
* **config-flow:** say what the model choice changes ([adf7f4d](https://github.com/janmilinds/ha-airfi/commit/adf7f4daca5ee9916fb1f1056f8607241f73f231))
* **config-flow:** set the entry up once after reconfiguring ([bd74e79](https://github.com/janmilinds/ha-airfi/commit/bd74e79748300f3de62e28973deb8f152c4dbdb6))
* **config-flow:** translate the device list options ([23f068b](https://github.com/janmilinds/ha-airfi/commit/23f068bdd7bf36e189fe02c7661bf084a5a5acee))
* **config-flow:** word the manual option the same way everywhere in Swedish ([0b6edd4](https://github.com/janmilinds/ha-airfi/commit/0b6edd4a8ec7afe0f560e7654f7d98fc46801d32))
* **coordinator:** mask the serial number in logs ([91f5814](https://github.com/janmilinds/ha-airfi/commit/91f581496bdd50d408044d90f08aa38789dd8749))
* **coordinator:** mask the serial number in the startup log ([22e1276](https://github.com/janmilinds/ha-airfi/commit/22e127659745b21d8aea7dd4c5eb38e6d6663529))
* **coordinator:** report failed writes as translated errors ([b5b6797](https://github.com/janmilinds/ha-airfi/commit/b5b6797481d1ce1c46b0532c387df03d83a22ad4))
* **coordinator:** update the device firmware version when it changes ([6aad5c7](https://github.com/janmilinds/ha-airfi/commit/6aad5c7508b7f47e5a2fc3ccee28c0d34db7f526))
* **diagnostics:** list each device's entities in a fixed order ([6a2d90a](https://github.com/janmilinds/ha-airfi/commit/6a2d90a17c6eccdfcd7c46570986ad2cb4278e8d))
* **diagnostics:** list entities that are disabled by default ([a6dec11](https://github.com/janmilinds/ha-airfi/commit/a6dec1154d421dbf795af5ff30f3536f50cead25))
* **discovery:** close the socket when its setup fails ([6dbaadb](https://github.com/janmilinds/ha-airfi/commit/6dbaadb4c1f30f9266d7c08a269b3a7ceaf507bc))
* **discovery:** listen only to the multicast group ([f17bd9a](https://github.com/janmilinds/ha-airfi/commit/f17bd9afd0d82aa24712ac1ab4f5e45b972ab622))
* **entity:** confirm writes promptly ([861b790](https://github.com/janmilinds/ha-airfi/commit/861b7903a66125e9e5704ef51ff7b657750c0fb5))
* **manifest:** declare the integration category ([69c08b3](https://github.com/janmilinds/ha-airfi/commit/69c08b3739ed406e1cecfff95386e77aa0d5d23a))
* **repairs:** open the address repair without an error ([546ff25](https://github.com/janmilinds/ha-airfi/commit/546ff25f70a33fa97f83571a4dfe7c18571cd0cf))
* **repairs:** set the entry up once after the address is fixed ([22d77a1](https://github.com/janmilinds/ha-airfi/commit/22d77a135bb0d1fd0cf0b616a397d2e0cbc92c90))
* **sensor:** swap the supply and extract air temperature icons ([176869a](https://github.com/janmilinds/ha-airfi/commit/176869aa1375fe57bc41e9e388facdb942add896))
* **switch:** offer boosted cooling from register map 2.1 ([5212b12](https://github.com/janmilinds/ha-airfi/commit/5212b12728aecf2df6f15ebffcc6778eda3ae37e))

## [1.1.0](https://github.com/janmilinds/ha-airfi/compare/v1.0.0...v1.1.0) (2026-11-25)


### 🎉 What's new

* Airfi now requires Home Assistant 2026.11 or newer. On Home Assistant 2026.4 to 2026.10, Airfi stays on 1.0.0, which keeps working; this update is not offered there. ([bbcca09](https://github.com/janmilinds/ha-airfi/commit/bbcca09ba6199b97c506d895ce70cf19bc078ccc))
* Each release now includes an `airfi.zip` file, which Home Assistant installs the update from.


### 🐛 Fixed

* The **Device connection** and **Supply air temperature** entities show their attribute names instead of raw keys: *Update interval*, *Connection type* with the value *Modbus TCP*, and *Current supply air temperature*. ([07bf8a2](https://github.com/janmilinds/ha-airfi/commit/07bf8a2775f30c5d3a75297fb7e7aa322a3e7b34))

## [1.0.0] - 2026-04-26

### Added

- Airfi device integration for Home Assistant via Modbus TCP
- Automatic device discovery over UDP multicast, with manual host entry as fallback and reconfigure support
- Fan entity with 5-level speed control and at-home/away mode (on/off)
- Supply air temperature setting (number entity) with current supply air temperature shown as a state attribute
- Temperature sensors: supply air, extract air, outdoor air, exhaust air
- Relative humidity sensor
- Device connectivity binary sensor
- Function switches for fireplace, sauna and boosted cooling (when supported by device firmware)
- Diagnostic sensor entities for deeper device visibility
- Diagnostics snapshot with sensitive data redaction
- Repair flow for connection issues
- Localisation: English, Finnish, Swedish and Polish translations
- Local installation via HACS custom repository

---

**Full Changelog**: <https://github.com/janmilinds/ha-airfi/commits/v1.0.0>

## [1.0.0-rc.2] - 2026-04-16

### Changed

- All device data is now read in a single connection per update cycle, and state changes no longer trigger an additional immediate read — reduces network load on the device and improves update reliability
- Sensor and binary sensor entities now update in parallel, improving how quickly Home Assistant reflects the latest device state
- **Breaking:** Renamed `device_connectivity` binary sensor (was `api_connectivity`) — update any automations or dashboards using `binary_sensor.<name>_api_connectivity` to `binary_sensor.<name>_device_connectivity`
- When device discovery cannot open a network socket (e.g. the port is already in use), you now see a clear error instead of a generic "No devices found" message
- Setup now shows separate error messages for unsupported firmware versus unreadable device data

### Fixed

- Fan and switch states shown in Home Assistant could get stuck after a manual change and not reflect actual device state; state is now confirmed on every scheduled update
- Version number from device registers could fail to parse with certain values — now handled gracefully
- A port conflict during automatic device IP recovery could crash the integration instead of gracefully skipping rediscovery

### Removed

- Diagnostics snapshot contained leftover placeholder fields and a duplicate host entry

---

**Full Changelog**: <https://github.com/janmilinds/ha-airfi/compare/v1.0.0-rc.1...v1.0.0-rc.2>

## [1.0.0-rc.1] - 2026-04-15

### Added

- Raise a repairs issue for unsupported firmware version
- Supply air temperature state attribute for temperature setting entity

### Changed

- Adjustments to default icons

### Fixed

- Missing temperature unit for supply air temperature setting
- Read modbus register version directly from input registers

---

**Full Changelog**: <https://github.com/janmilinds/ha-airfi/compare/v1.0.0-beta.4...v1.0.0-rc.1>

## [1.0.0-beta.4] - 2026-04-11

### Added

- Supply air temperature setting
- Function switches for fireplace, sauna and boosted cooling functions (if supported by device firmware)
- Mock AHU device for development and testing purposes, simulating Modbus TCP communication and dynamic sensor values.

### Fixed

- Fan state UI bouncing when turning fan on/off; added optimistic state handling to update HA state immediately.

---

**Full Changelog**: <https://github.com/janmilinds/ha-airfi/compare/v1.0.0-beta.3...v1.0.0-beta.4>

## [1.0.0-beta.3] - 2026-04-08

### Added

- Icon translations and icon mappings for states.
- Diagnostic insights: new diagnostic sensor entities and diagnostics support for deeper device visibility.
- Repairs & utilities: expanded repairs flow support and added an error-mapping utility.
- Documentation: added Quality Scale report and expanded user/developer docs.

### Changed

- Translations updated.
- Refactor & robustness: centralised error handling, consolidated version/options logic, moved initial device handshake, and removed several unused listeners.
- Docs overhaul: major updates to README, Getting Started and Configuration docs;
- Improved config flow typing and integration options.
- Test coverage up to 100% for all major modules; added tests for config flow, coordinator, API client, entities and repairs.

### Fixed

- Stability fixes: hardened recovery/error mapping, fixed double-logging, corrected host handling, guarded model-name parsing, and addressed compliance issues.
- Sensor correctness: added proper state_class for temperature sensors.

### Removed

- Unnecessary service-action implementation.
- Unused coordinator/listeners.py from template.

---

**Full Changelog**: <https://github.com/janmilinds/ha-airfi/compare/v1.0.0-beta.2...v1.0.0-beta.3>

## [1.0.0-beta.2] - 2026-03-28

### Added

- Localisation: added Finnish, Swedish and Polish translations and improved English translations. (PR #8)

### Changed

- Standardised naming and documentation; clarified wording by removing references to credentials/authentication. (PR #7)
- Removed reauthentication-related UI/logic (the integration does not use authentication). (PR #7)
- Refactored entity descriptions to use `translation_key` for proper localisation (fan and sensor entities). (PR #8)
- Coordinator / API client focus moved to Modbus communication and host rediscovery handling; diagnostics, services and messages updated to reflect Modbus usage (e.g. `api` → `modbus`, adjusted diagnostic fields). (PR #7)

### Removed

- Removed reauthentication flow, and several unused helper modules/templates that were only relevant to credential flows. (PR #7)

### Notes

- These changes are primarily documentation, i18n and code-quality improvements that simplify the config flow and enable translations. Related to issue #5.

---

**Full Changelog**: <https://github.com/janmilinds/ha-airfi/compare/v1.0.0-beta.1...v1.0.0-beta.2>

## [1.0.0-beta.1] - 2026-03-27

First public beta release.

### Added

- Airfi device integration for Home Assistant via Modbus TCP
- Automatic device discovery over UDP multicast
- Config flow with autodiscovery selection, manual fallback, and reconfigure support
- Fan entity with speed control (5 levels) and at-home/away mode (on/off)
- Temperature sensors (supply air, extract air, outdoor air, exhaust air)
- Relative humidity sensor
- Connectivity binary sensor
- Reload data service action
- Diagnostics support with sensitive data redaction
- Repair flow for connection issues
- Brand assets (light and dark icons) for Home Assistant brands proxy
- Local installation via HACS custom repository

---

**Full Changelog**: <https://github.com/janmilinds/ha-airfi/commits/v1.0.0-beta.1>
