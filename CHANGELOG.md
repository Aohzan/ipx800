# Changelog

## [3.19.2](https://github.com/Aohzan/ipx800/compare/3.19.1...3.19.2) (2026-12-30)

### Bug Fixes

* install from the release archive ([#108](https://github.com/Aohzan/ipx800/issues/108)) ([0c4985e](https://github.com/Aohzan/ipx800/commit/0c4985ec8a34bbb13d473be46aef53f1803046de))

## [3.19.1](https://github.com/Aohzan/ipx800/compare/3.19.0...3.19.1) (2026-12-15)

### Bug Fixes

* **deps:** bump pypx800 to 2.6.2 ([#105](https://github.com/Aohzan/ipx800/issues/105)) ([42e7fac](https://github.com/Aohzan/ipx800/commit/42e7fac32d196065d4fe33e2a6ba4826d9b97d19)), closes [#103](https://github.com/Aohzan/ipx800/issues/103)
* retry reads that return an Error status ([#104](https://github.com/Aohzan/ipx800/issues/104)) ([0eb9172](https://github.com/Aohzan/ipx800/commit/0eb9172cc2f66b34a6e7fdf00bfd5965e21916fe)), closes [#103](https://github.com/Aohzan/ipx800/issues/103)

## [3.19.0](https://github.com/Aohzan/ipx800/compare/3.18.0...3.19.0) (2026-11-12)

### Features

* keep the push registration when an entity ID changes ([06f4415](https://github.com/Aohzan/ipx800/commit/06f441550c801ae5ec776d8a7878f37cdf5aec4d))
* require Home Assistant 2026.11 ([11fc7e5](https://github.com/Aohzan/ipx800/commit/11fc7e5e3ec0f8d72acbcfb5d0fc6f0f2ac32001))

## [3.18.0](https://github.com/Aohzan/ipx800/compare/3.17.0...3.18.0) (2026-10-29)

### Features

* modernize the integration for Home Assistant 2026.10 ([47a01aa](https://github.com/Aohzan/ipx800/commit/47a01aa587fe03e28ec829e4654d7d4f9afda719))
* ship the brand images with the integration ([7c13eb5](https://github.com/Aohzan/ipx800/commit/7c13eb52db636998a591281cb801eb1c2dd27635))

### Bug Fixes

* delete the authentication repair issue after a reload ([8deb1e9](https://github.com/Aohzan/ipx800/commit/8deb1e9dbd8433c94e0209fe2674df65b9049089))
* **deps:** bump pypx800 to 2.6.1 ([33750ba](https://github.com/Aohzan/ipx800/commit/33750bad15af514bdd342f5fcaeef60dd160a1d4))
* **number:** read and set counters configured as numbers ([798c353](https://github.com/Aohzan/ipx800/commit/798c35371134455518f17cfbdd84aab52250483c))
* **number:** send an integer to set a counter ([016f889](https://github.com/Aohzan/ipx800/commit/016f889def98e762e3de17716b563bf0b620d312))
* refuse a scan interval of 0 ([00d5819](https://github.com/Aohzan/ipx800/commit/00d58195a2dbf0e2abd3782dccca5ee8b027e3b8))
* skip an X-4FP zone configured without ext_id ([cdcf647](https://github.com/Aohzan/ipx800/commit/cdcf6474b50d49cbd2e2e387c1e288da632c71d7))
* translate the operation of the command errors ([6d9804e](https://github.com/Aohzan/ipx800/commit/6d9804e78ca832536f464dae5a022015c3e9791a))

## [3.17.0](https://github.com/Aohzan/ipx800/compare/3.16.1...3.17.0) (2026-10-13)

### Features

* add EnOcean actuators as switches ([c5d69d4](https://github.com/Aohzan/ipx800/commit/c5d69d4abc5dd7801a50cc99dc712219c84da36b)), closes [#74](https://github.com/Aohzan/ipx800/issues/74)

### Bug Fixes

* link devices to the controller with via_device_id ([939bc9e](https://github.com/Aohzan/ipx800/commit/939bc9e9d5a1a6895a001be5b2b46711d1a1627c)), closes [#85](https://github.com/Aohzan/ipx800/issues/85)
* warn when X-PWM devices lack web credentials ([ab5648c](https://github.com/Aohzan/ipx800/commit/ab5648c8173952e7e37bb5b919ea2837bae8ca64)), closes [#82](https://github.com/Aohzan/ipx800/issues/82)

## [3.16.1](https://github.com/Aohzan/ipx800/compare/3.16.0...3.16.1) (2026-10-13)

### Bug Fixes

* poll virtual analog inputs ([bc613c8](https://github.com/Aohzan/ipx800/commit/bc613c89c86d1254074dd7022f25bf943a7fc4dd)), closes [pypx800#10](https://github.com/Aohzan/pypx800/issues/10)

## [3.16.0](https://github.com/Aohzan/ipx800/compare/3.15.0...3.16.0) (2026-09-22)

### Features

* add controller uptime, load and clock diagnostics ([a62b4d1](https://github.com/Aohzan/ipx800/commit/a62b4d1c9a0f55a870ba0c6c2993ad6249308995))

### Bug Fixes

* address command retry review feedback ([26c0a33](https://github.com/Aohzan/ipx800/commit/26c0a336e7b56b6c3014c6af1c2a912c81e483de))
* bound freshness of temporarily missing IPX response fields ([0e06a2a](https://github.com/Aohzan/ipx800/commit/0e06a2ab57100bf428ecaabb072e0610dae6ff9b))
* bound transient read recovery independently of scan interval ([4193d5f](https://github.com/Aohzan/ipx800/commit/4193d5f92e2ce0e1e804cafe1555d79bd7bac946))
* preserve field recovery, snapshot RGB targets and isolate XML polling ([8d2b891](https://github.com/Aohzan/ipx800/commit/8d2b891b4f18d850bb286748ec4fe4e26028950b))
* propagate IPX command failures to Home Assistant callers ([8d19819](https://github.com/Aohzan/ipx800/commit/8d19819750fc31a3779e85dc920f4fa7f8acea90))
* resolve push requests against live IPX entries ([235f1f6](https://github.com/Aohzan/ipx800/commit/235f1f63b418096025ea86790c282c1f2b4693b4)), closes [#6](https://github.com/Aohzan/ipx800/issues/6)
* restore release metadata and cover XML diagnostics with tests ([ef219a7](https://github.com/Aohzan/ipx800/commit/ef219a7914937535534ce576a23f192400bac81c))
* share cover tracking and retry generic IPX errors ([#16](https://github.com/Aohzan/ipx800/issues/16)) ([7bf4556](https://github.com/Aohzan/ipx800/commit/7bf455678c24c2d5facb2fb0d7bde48fe6b44e06))
* stop unauthenticated XML polling after five failures ([b55d668](https://github.com/Aohzan/ipx800/commit/b55d6686c6cae1fb01c0483f3d58c236eda0dc89))
* synchronize direct pushes with coordinator fields and availability ([7a494ee](https://github.com/Aohzan/ipx800/commit/7a494eec533f9a9d841fcefa6c68afe88a02e995)), closes [#5](https://github.com/Aohzan/ipx800/issues/5)

## [3.15.0](https://github.com/Aohzan/ipx800/compare/3.14.0...3.15.0) (2026-09-18)

### Features

* add retry for idempotent commands ([8f5f80e](https://github.com/Aohzan/ipx800/commit/8f5f80e437a5d08ebee6ba4c30b0c5f18b648952))

## [3.14.0](https://github.com/Aohzan/ipx800/compare/3.13.1...3.14.0) (2026-09-14)

### Features

* add controller uptime, load and clock diagnostics ([c7c5675](https://github.com/Aohzan/ipx800/commit/c7c567525c9914060a266e2e1c7d6268b77ce1c5))

### Bug Fixes

* bound freshness of temporarily missing IPX response fields ([0e347dc](https://github.com/Aohzan/ipx800/commit/0e347dc8ebb8e1a98d3e18888662e8f3fc36bc47))
* bound transient read recovery independently of scan interval ([b2a70c8](https://github.com/Aohzan/ipx800/commit/b2a70c8d6e4d8142c92db7d5466cbf1d3e994467))
* preserve field recovery, snapshot RGB targets and isolate XML polling ([93a75cd](https://github.com/Aohzan/ipx800/commit/93a75cdaf8839ef15b34bfa70eddcbbc35d43b20))
* propagate IPX command failures to Home Assistant callers ([4983f3e](https://github.com/Aohzan/ipx800/commit/4983f3ec0023f31195484eedcbabf9b0baa8a1de))
* resolve push requests against live IPX entries ([4180c17](https://github.com/Aohzan/ipx800/commit/4180c179ae1a4f58b1fcb032a2c8f65542d050c4)), closes [#6](https://github.com/Aohzan/ipx800/issues/6)
* restore release metadata and cover XML diagnostics with tests ([20cc874](https://github.com/Aohzan/ipx800/commit/20cc8744e559b04c1d1f229ee31c9bb6aa97e855))
* stop unauthenticated XML polling after five failures ([391a96e](https://github.com/Aohzan/ipx800/commit/391a96e92edc3f5350e712edc1384ebe7040ef8b))
* synchronize direct pushes with coordinator fields and availability ([4fa90b1](https://github.com/Aohzan/ipx800/commit/4fa90b1c56c248cc604486c2cf416b61f6f47525)), closes [#5](https://github.com/Aohzan/ipx800/issues/5)

## [3.13.1](https://github.com/Aohzan/ipx800/compare/3.13.0...3.13.1) (2026-06-17)

### Bug Fixes

* handle missing X4VR key in cover state to avoid KeyError ([f0c89b9](https://github.com/Aohzan/ipx800/commit/f0c89b9f4d1b6dd0fcce242e997cc18d3f9946e7))
* mark entities unavailable instead of crashing when extension data is missing ([919a1d8](https://github.com/Aohzan/ipx800/commit/919a1d8dc867540e2e67db179bac8eafc4c66b39))
* mark entities unavailable on missing key for all extensions ([21d10b1](https://github.com/Aohzan/ipx800/commit/21d10b1a58794706cf62d9e8aaa88e3f1f7e49fa))

## [3.13.0](https://github.com/Aohzan/ipx800/compare/3.12.3...3.13.0) (2026-06-17)

### Features

* allow to delete devices ([#81](https://github.com/Aohzan/ipx800/issues/81)) ([0158058](https://github.com/Aohzan/ipx800/commit/01580585340c3ac5531511001186225823cd3af9))

## [3.12.3](https://github.com/Aohzan/ipx800/compare/3.12.2...3.12.3) (2026-01-30)

### Bug Fixes

* new error when opening option configflow ([0558e95](https://github.com/Aohzan/ipx800/commit/0558e95a615883cf4c2c0d5202b8a2b3bf71d108))

## [3.12.2](https://github.com/Aohzan/ipx800/compare/3.12.1...3.12.2) (2026-01-30)

### Bug Fixes

* error when opening option configflow ([9c670b2](https://github.com/Aohzan/ipx800/commit/9c670b29e59e8304e91122c4909cdaa971301c92))

## [3.12.1](https://github.com/Aohzan/ipx800/compare/3.12.0...3.12.1) (2026-01-30)

### Bug Fixes

* remove URL from translations files ([3366a46](https://github.com/Aohzan/ipx800/commit/3366a46032945486556336e874cc47dbee69bbf5))

## [3.12.0](https://github.com/Aohzan/ipx800/compare/3.11.0...3.12.0) (2025-05-06)

### Features

* add state refresh during cover operations ([#71](https://github.com/Aohzan/ipx800/issues/71)) ([555ec3e](https://github.com/Aohzan/ipx800/commit/555ec3ec375d185b83643034a480462437be4734))

## [3.11.0](https://github.com/Aohzan/ipx800/compare/3.10.1...3.11.0) (2025-04-22)

### Bug Fixes

* change on climate preset ([b7cb85c](https://github.com/Aohzan/ipx800/commit/b7cb85c5f41f2bee262ab7cc2d53d96fa295988d))

### Features

* add release ([#69](https://github.com/Aohzan/ipx800/issues/69)) ([9038385](https://github.com/Aohzan/ipx800/commit/90383850ebfbcb49ad062b5b0457fcae6654e331))

## 3.10.1

* Fix change on climate feature

## 3.10.0

* Add capacity to disable check host on push

## 3.9.1

* Fix translation key and json files

## 3.9.0

* Add icon for climate custom preset_mode

## 3.8.4

* Bump pypx800 to 2.5.1

## 3.8.3

* Fix regression introduced in 3.8.2

## 3.8.2

* Fix deprecated code

## 3.8.1

* Fix bulk update API endpoint introduced in previous version with the invert_value option for binary sensor introduced in version 3.6.1

## 3.8.0

* Add new API endpoint to push all states at once from the IPX800 (bulk update). See README for more information
* Add extra_url for each API endpoint with the IPX name to support push from multiple IPX entries

## 3.7.0

* Add support for analog X-ENO sensors

## 3.6.1

* Add an option to invert the value read from a binary sensor

## 3.6.0

* Add number entity for VA and counter

## 3.5.0

* Update code according to deprecations
* Set type for sensor values

## 3.4.2

* Fix global push

## 3.4.1

* Fix API auth check method

## 3.4.0

* Fix global refresh from push. Update your URL by: `/api/ipx800v4_refresh/on`

## 3.3.0

* Replace deprecated `async_get_registry` method

## 3.2.0

* Add API to ask a full state refresh
* Code improvements

## 3.1.0

* Add counter support

## 3.0.0

* /!\ Entities uniqueid different, remove old entry before restart
* Add options flow to set update interval
* Add configuration url
* Fix XTHL device

## 2.8.0

* Add cover tilt (BSO)

## 2.7.0

* Lights fixes and enhancements

## 2.6.0

* /!\ Home-Assistant >= 2021.9.0 required
* Une new native value sensor for X-THL
* Simplify code

## 2.5.0

* Set X-THL as statistics sensors
* Optimizations

## 2.4.1

* Fix API authentication verification

## 2.4.0

* BREAKING CHANGE: Authentication now needed to PUSH data from IPX800. See README for more information
* Check source IP for PUSH call to check if the call is made by the IPX800 IP

## 2.3.0

* Use new color mode for lights
* Add `default_brightness` for XPWM lights, to turn on the light to a defined brightness instead of 100%

## 2.2.0

* Add Virtual Analog Input

## 2.1.2

* Fix climate value

## 2.1.1

* Fix async related issues
* Use climate presets

## 2.1.0

* Use async request
* Optimize request
* Fix devices issues

## 2.0.0

* Major rewrite: remove old entry and entities before upgrade
* Rename to ipx800v4 to avoid conflict with others ipx800 versions
* Added in integration panel (just for information, no settings)
* Add Devices
* Fix request error and related issues (thanks @guigeek38)
* Add light toggle
* Add logo
* Add API url to push multiple data at once

## 1.8.2

* Fix polling key for VirtualOut switch

## 1.8.1

* Remove the wrong climate setup error

## 1.8

* Add X-4FP support
* Add Fil Pilote through relay support <https://www.gce-electronics.com/fr/nos-produits/314-module-diode-fil-pilote-.html>
* Fix user/password as optional parameters

## 1.7

* Fix Python import missing in 0.115

## 1.6

* Bump pypx800: fix cover id with many extensions

## 1.5

* Add Stop for cover
* Bump pypx800

## 1.4

* Round X-THL values

## 1.3

* Fix pypx800 library classes names
* Comments normalization

## 1.2

* Fix set cover position

## 1.1

* Fix transition for XDimmer and XPWM lights
* Fix cover position
* Fix async error

## 1.0

* Initial finalrelease
