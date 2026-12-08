# Binance Phase 2 OOS data audit

Locked UTC interval 2025-01-01T00:00:00+00:00 inclusive to 2026-12-08T00:00:00+00:00 exclusive.
Preregistration SHA-256 d8596d752f6f9db31d357ba6dcf0815013d764e549062b4979a1a80c5a8920b1.

**PASS: verified locked-window coverage**


## Coverage

| Symbol | 15m expected | Futures trade | Futures mark | Tradable | Actual spot | 1H complete | 4H complete | Funding count | Funding alignment |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BTCUSDT | 67,776 | 67,776 | 67,776 | 67,776 | 67,776 | 16,944 | 4,236 | 2,118 / 2,118 | 100.000% |
| ETHUSDT | 67,776 | 67,776 | 67,776 | 67,776 | 67,776 | 16,944 | 4,236 | 2,118 / 2,118 | 100.000% |

## Gaps and UTC funding

- BTCUSDT trade 15m: zero gaps.
- BTCUSDT mark 15m: zero gaps.
- BTCUSDT spot 15m: zero gaps.
- BTCUSDT funding: zero gaps.
- BTCUSDT: 1,009 source clock offsets mapped to their scheduled boundary. Maximum offset 26 ms.
- ETHUSDT trade 15m: zero gaps.
- ETHUSDT mark 15m: zero gaps.
- ETHUSDT spot 15m: zero gaps.
- ETHUSDT funding: zero gaps.
- ETHUSDT: 1,009 source clock offsets mapped to their scheduled boundary. Maximum offset 26 ms.

Missing observations retain null values and cannot trade. Archive and REST absence establishes the coverage gap. The exchange cause remains unknown from these inputs.

## Native timeframe reconciliation

- BTCUSDT 1h 2025-01: 744 common complete bars out of 744 native rows, 0 price differences, 0 time differences, 2 volume differences.
  - 2025-01-29T01:00:00+00:00: 15m rollup 3267.04300000, native 3718.57300000 base units.
  - 2025-01-29T02:00:00+00:00: 15m rollup 3606.95500000, native 3752.32000000 base units.
- BTCUSDT 1h 2025-07: 744 common complete bars out of 744 native rows, 0 price differences, 0 time differences, 0 volume differences.
- BTCUSDT 1h 2026-01: 744 common complete bars out of 744 native rows, 0 price differences, 0 time differences, 0 volume differences.
- BTCUSDT 1h 2026-07: 744 common complete bars out of 744 native rows, 0 price differences, 0 time differences, 0 volume differences.
- BTCUSDT 1h December bounded REST: 168 common complete bars out of 168 native rows, 0 price differences, 0 time differences, 0 volume differences.
- BTCUSDT 4h 2025-01: 186 common complete bars out of 186 native rows, 0 price differences, 0 time differences, 1 volume differences.
  - 2025-01-29T00:00:00+00:00: 15m rollup 14328.14300000, native 14925.03800000 base units.
- BTCUSDT 4h 2025-07: 186 common complete bars out of 186 native rows, 0 price differences, 0 time differences, 0 volume differences.
- BTCUSDT 4h 2026-01: 186 common complete bars out of 186 native rows, 0 price differences, 0 time differences, 0 volume differences.
- BTCUSDT 4h 2026-07: 186 common complete bars out of 186 native rows, 0 price differences, 0 time differences, 0 volume differences.
- BTCUSDT 4h December bounded REST: 42 common complete bars out of 42 native rows, 0 price differences, 0 time differences, 0 volume differences.
- ETHUSDT 1h 2025-01: 744 common complete bars out of 744 native rows, 0 price differences, 0 time differences, 2 volume differences.
  - 2025-01-29T01:00:00+00:00: 15m rollup 52925.90700000, native 61486.01400000 base units.
  - 2025-01-29T02:00:00+00:00: 15m rollup 68696.73600000, native 70282.47700000 base units.
- ETHUSDT 1h 2025-07: 744 common complete bars out of 744 native rows, 0 price differences, 0 time differences, 0 volume differences.
- ETHUSDT 1h 2026-01: 744 common complete bars out of 744 native rows, 0 price differences, 0 time differences, 0 volume differences.
- ETHUSDT 1h 2026-07: 744 common complete bars out of 744 native rows, 0 price differences, 0 time differences, 0 volume differences.
- ETHUSDT 1h December bounded REST: 168 common complete bars out of 168 native rows, 0 price differences, 0 time differences, 0 volume differences.
- ETHUSDT 4h 2025-01: 186 common complete bars out of 186 native rows, 0 price differences, 0 time differences, 1 volume differences.
  - 2025-01-29T00:00:00+00:00: 15m rollup 292539.67700000, native 302685.52500000 base units.
- ETHUSDT 4h 2025-07: 186 common complete bars out of 186 native rows, 0 price differences, 0 time differences, 0 volume differences.
- ETHUSDT 4h 2026-01: 186 common complete bars out of 186 native rows, 0 price differences, 0 time differences, 0 volume differences.
- ETHUSDT 4h 2026-07: 186 common complete bars out of 186 native rows, 0 price differences, 0 time differences, 0 volume differences.
- ETHUSDT 4h December bounded REST: 42 common complete bars out of 42 native rows, 0 price differences, 0 time differences, 0 volume differences.

Higher-timeframe rollups use the exact 15m inputs. Native base-volume disagreements remain documented with each value. Price or timestamp disagreements fail the audit.

## SHA-256 provenance

Raw manifest SHA-256 7a86316c899ffc8cf78774f30eec3885f732b87002cdb34d5b7e1eda005660d0. 298 payloads matched published Binance sidecars. The bounded REST payloads have separately recorded local hashes.

| Processed input | SHA-256 |
|---|---|
| BTCUSDT_15m.parquet | ec1905527315b7eae2aaa4b08fda36bd0e9fe98bbd238af4ee759978593018b0 |
| BTCUSDT_funding.parquet | 7c4202cef0b0331966e48f4c8e57cabf351030ada74d356eca5b56e9fa29cf54 |
| BTCUSDT_spot_15m.parquet | 7fb3172540a2e6e0ae5bab5eeddb297624d8badb239ba0b944e7818a95bb9262 |
| BTCUSDT_1h.parquet | 20e65ea65dabe7087d854105349f104eac2624badb7da1e2d08b069eb484136a |
| BTCUSDT_4h.parquet | 7cc8d7e62a6b86af36524877d803af61db3828244248ccc1eb378d05fb1f8a91 |
| ETHUSDT_15m.parquet | b219a86e89412363cb1de84895512c9b9155049de4f803ed929d907e8c7647de |
| ETHUSDT_funding.parquet | ef445389c1e5720d39b7f3e826ce4695024a6234bba4a88818e307bcaff25044 |
| ETHUSDT_spot_15m.parquet | c29bc536c3291637dd48356c4d22a2757a925a6caad621edafe491a45d3b8ddf |
| ETHUSDT_1h.parquet | 3cb95cf7a41a745a8a5f23eb0c66b37f8af55de547909429daba3875d2ebc4ca |
| ETHUSDT_4h.parquet | ead3b7014fb7ef840de9b3fb1ac4d033eed4a618acea0b9ea878755c33337d48 |

<details><summary>Raw payloads and archive availability</summary>

| Source | Rows | Local SHA-256 | Official sidecar / availability |
|---|---:|---|---|
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-01.zip | 2976 | 0867b0b8e22069621de45df42cc49a8df1b8217cf777529b1df6d43253927588 | 0867b0b8e22069621de45df42cc49a8df1b8217cf777529b1df6d43253927588 |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-02.zip | 2688 | 44280cf80923ec6ee42e28e4606723b2f36909eab5c334ee5aee132ff989f12b | 44280cf80923ec6ee42e28e4606723b2f36909eab5c334ee5aee132ff989f12b |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-03.zip | 2976 | aea345f1561a16710812658f2d435f0e02de5fc25d7ba8ad821526d67b2ab229 | aea345f1561a16710812658f2d435f0e02de5fc25d7ba8ad821526d67b2ab229 |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-04.zip | 2880 | 6a5166823a9e80e25f520a8e7e26f34550c975e26bd1c5bb95a20d530b89bfa5 | 6a5166823a9e80e25f520a8e7e26f34550c975e26bd1c5bb95a20d530b89bfa5 |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-05.zip | 2976 | 303a174c2d15248fe00342ac2b01bec41bb4e11c4a5d26d480e2a382808bc020 | 303a174c2d15248fe00342ac2b01bec41bb4e11c4a5d26d480e2a382808bc020 |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-06.zip | 2880 | 4c980922647b630dbf146cb80934776930f8b4a9b419967710ecb8ce398e036d | 4c980922647b630dbf146cb80934776930f8b4a9b419967710ecb8ce398e036d |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-07.zip | 2976 | dd5bb32a02e5a3dc93717530abe572f41e1bc50b920daad6e226bb6024e52b51 | dd5bb32a02e5a3dc93717530abe572f41e1bc50b920daad6e226bb6024e52b51 |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-08.zip | 2976 | b8965932ae4008e4f1f8ec1ed344f11fbd1f743b44679dacfab665f05414aced | b8965932ae4008e4f1f8ec1ed344f11fbd1f743b44679dacfab665f05414aced |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-09.zip | 2880 | fcfe6d1c17890b82788b13707bbdc99694361f701a49f15347c8f0e85e55fd1f | fcfe6d1c17890b82788b13707bbdc99694361f701a49f15347c8f0e85e55fd1f |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-10.zip | 2976 | 14f11249137327f5ecadfaceab1eea9ba87f819298af645998fc9bd2cde02b77 | 14f11249137327f5ecadfaceab1eea9ba87f819298af645998fc9bd2cde02b77 |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-11.zip | 2880 | 66c714d54807c313814d0aef6ee2ef21e07e311605b47c23ae32978c721a4b23 | 66c714d54807c313814d0aef6ee2ef21e07e311605b47c23ae32978c721a4b23 |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-12.zip | 2976 | d497e319364b0c13a0cd59e0192568ea1542e8f430844046189a8cf534895805 | d497e319364b0c13a0cd59e0192568ea1542e8f430844046189a8cf534895805 |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-01.zip | 2976 | 065fc8cf21f51ad6bd043fa670ba2dbc8c6030efd5dff63d5d4a9d99e0b88d0b | 065fc8cf21f51ad6bd043fa670ba2dbc8c6030efd5dff63d5d4a9d99e0b88d0b |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-02.zip | 2688 | 983c066f0cf0171466e89d7596433f5ac717ea8c805fe5b650a83b3176cd92c1 | 983c066f0cf0171466e89d7596433f5ac717ea8c805fe5b650a83b3176cd92c1 |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-03.zip | 2976 | ea25e84ddffdcc8b7ba68fb47363daee6a9ef53941f152c9ebf6d4e165d32bf8 | ea25e84ddffdcc8b7ba68fb47363daee6a9ef53941f152c9ebf6d4e165d32bf8 |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-04.zip | 2880 | 0bc151133aa47be76f535539e25c04970bd6d0afd54e532951638dc8330fcc58 | 0bc151133aa47be76f535539e25c04970bd6d0afd54e532951638dc8330fcc58 |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-05.zip | 2976 | 1c0a865f62ddca9890f5d7bbe901b7261a3818785594d960f5fce36ee7ce81f5 | 1c0a865f62ddca9890f5d7bbe901b7261a3818785594d960f5fce36ee7ce81f5 |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-06.zip | 2880 | 54369ae74f8122e0d3c8152807f78ec3ced435a8b0ab59c5efcea2cbad878857 | 54369ae74f8122e0d3c8152807f78ec3ced435a8b0ab59c5efcea2cbad878857 |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-07.zip | 2976 | 10df439d8404a31fc55ed91fe0169b79db3fa3e7a8c83bc2eb704004eadea1c2 | 10df439d8404a31fc55ed91fe0169b79db3fa3e7a8c83bc2eb704004eadea1c2 |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-08.zip | 2976 | 0702d68a42de591fb39929d10327f1258ce1d59b9d81158c07e412029eb36306 | 0702d68a42de591fb39929d10327f1258ce1d59b9d81158c07e412029eb36306 |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-09.zip | 2880 | e879fa6903fd905201bd1f59e456773638cdf8c13848da79331cee89b0046964 | e879fa6903fd905201bd1f59e456773638cdf8c13848da79331cee89b0046964 |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-10.zip | 2976 | 4c146566bbff66b73f4058120be7d2188d7cef4d2fd7c0deab8308233de80b85 | 4c146566bbff66b73f4058120be7d2188d7cef4d2fd7c0deab8308233de80b85 |
| futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11.zip | 2880 | d90179e3b841e91700c1ff755417895982d927784e40aee171a867f4d5e2bc1c | d90179e3b841e91700c1ff755417895982d927784e40aee171a867f4d5e2bc1c |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2025-01.zip | 2976 | 0a8b80bc10afa49680aee80bc6c562e3d2b3ac011ab0848c3cdf9a46e17fea97 | 0a8b80bc10afa49680aee80bc6c562e3d2b3ac011ab0848c3cdf9a46e17fea97 |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2025-02.zip | 2688 | 37863bb5ee4367dfc0d33683a5809ba223ae95d57c8524ce52edf5cdf48a5a1c | 37863bb5ee4367dfc0d33683a5809ba223ae95d57c8524ce52edf5cdf48a5a1c |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2025-03.zip | 2976 | c7580a81a08e9b27b1b5fa68f6ffdcb1f0bfd35f7e5b156c7b82874157b7397c | c7580a81a08e9b27b1b5fa68f6ffdcb1f0bfd35f7e5b156c7b82874157b7397c |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2025-04.zip | 2880 | 216f041a965d568836572907c178789683fb4816224838a219ba7746b38248a7 | 216f041a965d568836572907c178789683fb4816224838a219ba7746b38248a7 |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2025-05.zip | 2976 | 6e7f672cadaaf8da91411021242b0321b804eda9c1e162b5abb56361ec2d8731 | 6e7f672cadaaf8da91411021242b0321b804eda9c1e162b5abb56361ec2d8731 |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2025-06.zip | 2880 | 7721fb960b5e117d7229b06b911a07e47c54bb3091fa45333e7512ced4b16204 | 7721fb960b5e117d7229b06b911a07e47c54bb3091fa45333e7512ced4b16204 |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2025-07.zip | 2976 | 5ba4d7745d1094246935d52656cf1d028ffb742b7d55124ef9f2b13625595116 | 5ba4d7745d1094246935d52656cf1d028ffb742b7d55124ef9f2b13625595116 |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2025-08.zip | 2976 | f5f08e7a9f93ca235f7715f207e82423fa6dedba0870b929849545a133c24368 | f5f08e7a9f93ca235f7715f207e82423fa6dedba0870b929849545a133c24368 |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2025-09.zip | 2880 | aff2eaafbcb3fe9ab554070c36d39799d0577d8b5047d7058c00914ebfb13a53 | aff2eaafbcb3fe9ab554070c36d39799d0577d8b5047d7058c00914ebfb13a53 |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2025-10.zip | 2976 | a18366cc56ae5f7d801df4096e0a244998e4f61f7eb8e8e77ea302183d47946e | a18366cc56ae5f7d801df4096e0a244998e4f61f7eb8e8e77ea302183d47946e |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2025-11.zip | 2880 | 42d47470a5c07f0f18549a479d6fa456e2fe486f1ba439a1cf5ed341b2c32a9c | 42d47470a5c07f0f18549a479d6fa456e2fe486f1ba439a1cf5ed341b2c32a9c |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2025-12.zip | 2976 | 3de7151c68db1bc4e46f318c935b52b73bd5a52620078ed8a59dc9ec71082e7c | 3de7151c68db1bc4e46f318c935b52b73bd5a52620078ed8a59dc9ec71082e7c |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2026-01.zip | 2976 | 3a4eed87e9c9e2e8a358929c968a45153daf1587401a339982821482db45fdb9 | 3a4eed87e9c9e2e8a358929c968a45153daf1587401a339982821482db45fdb9 |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2026-02.zip | 2688 | a1f67c6af5fdf9b5b82351ee635ef0faf3f304a9b9e21c7cc96a84a23f4b3a2b | a1f67c6af5fdf9b5b82351ee635ef0faf3f304a9b9e21c7cc96a84a23f4b3a2b |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2026-03.zip | 2976 | 79edfb409a35630cfb8894b883c2bcc4d5a3d6f78bf4d449585cc9e6e8f475e3 | 79edfb409a35630cfb8894b883c2bcc4d5a3d6f78bf4d449585cc9e6e8f475e3 |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2026-04.zip | 2880 | 6ef410191ddaf997e80df3499b15220871ef220eebfd879cc73216e9a0c09a3e | 6ef410191ddaf997e80df3499b15220871ef220eebfd879cc73216e9a0c09a3e |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2026-05.zip | 2976 | 68aed519485ae8e61f9fe9febbb766958b2cfaefc49be87eb079e04842cc8a8b | 68aed519485ae8e61f9fe9febbb766958b2cfaefc49be87eb079e04842cc8a8b |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2026-06.zip | 2784 | 81826f38cc91b1e7537831ffadfad9c8629401ef06925dd414d21dc5848187a6 | 81826f38cc91b1e7537831ffadfad9c8629401ef06925dd414d21dc5848187a6 |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2026-07.zip | 2976 | 6605e9b4bdfa6effd569f31cef331765c3dbe3836402f9aae77cc19da7be0b25 | 6605e9b4bdfa6effd569f31cef331765c3dbe3836402f9aae77cc19da7be0b25 |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2026-08.zip | 2976 | 20af7e93ee7fd78d9595e35c097f10f57b29f3bb3c40951aeb4306c95eb97d14 | 20af7e93ee7fd78d9595e35c097f10f57b29f3bb3c40951aeb4306c95eb97d14 |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2026-09.zip | 2880 | 1b1afebcb9fd2f6f939ace5ea664c2be697cb0c80e1635f21e659187b3c66f47 | 1b1afebcb9fd2f6f939ace5ea664c2be697cb0c80e1635f21e659187b3c66f47 |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2026-10.zip | 2976 | 7fb962b3dbf394ba56380cbd6143b4d4b1b3ba5abb038d5732dd704098361b10 | 7fb962b3dbf394ba56380cbd6143b4d4b1b3ba5abb038d5732dd704098361b10 |
| futures/um/monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2026-11.zip | 2880 | 77f8680b23cecf9d92f6fae67efb7ae0f61a42f90e4702ef30cd142c47e31dee | 77f8680b23cecf9d92f6fae67efb7ae0f61a42f90e4702ef30cd142c47e31dee |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2025-01.zip | 93 | df725010d55458866eb5a47e9ee708c6796c9d7e77b14c38342cea11f381815e | df725010d55458866eb5a47e9ee708c6796c9d7e77b14c38342cea11f381815e |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2025-02.zip | 84 | e918b90fb33df3a3317feea13807a892047f1ec86eeac100bdb7b3dd83285d46 | e918b90fb33df3a3317feea13807a892047f1ec86eeac100bdb7b3dd83285d46 |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2025-03.zip | 93 | a3b95cfb315641fbfddc61eb32adf2a2588afb7a3973a61f464aca007ad43e3f | a3b95cfb315641fbfddc61eb32adf2a2588afb7a3973a61f464aca007ad43e3f |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2025-04.zip | 90 | 01dbb7bd0135f98bd63bdde6b943cde1accc1770cabf92f68a1ec0653ced3888 | 01dbb7bd0135f98bd63bdde6b943cde1accc1770cabf92f68a1ec0653ced3888 |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2025-05.zip | 93 | e7355e2775b88009c984db1783bb8ed6b5f24ede2b52bb764151b5722d6a5e42 | e7355e2775b88009c984db1783bb8ed6b5f24ede2b52bb764151b5722d6a5e42 |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2025-06.zip | 90 | a1f4a40953740fa83ee9ad97776ff8325d1958654a67f1325614071a983819d4 | a1f4a40953740fa83ee9ad97776ff8325d1958654a67f1325614071a983819d4 |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2025-07.zip | 93 | b097dff828f6e43fece23db0d3cb98042a9d7bc19693b8cbfd051d88eb973b7b | b097dff828f6e43fece23db0d3cb98042a9d7bc19693b8cbfd051d88eb973b7b |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2025-08.zip | 93 | 1180129860b6e196e8d70bb9719e81573aa6b4acb423ba5ee7f82f10c836f7ab | 1180129860b6e196e8d70bb9719e81573aa6b4acb423ba5ee7f82f10c836f7ab |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2025-09.zip | 90 | 21dc6570fc6bffad0e7b5f9e99211b82ad07c95ab4f18c3a2daa3b95ec98344c | 21dc6570fc6bffad0e7b5f9e99211b82ad07c95ab4f18c3a2daa3b95ec98344c |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2025-10.zip | 93 | 9ecdedab6344fc4cdb154763266b8e09627a71c3cc5574cf868158b541c259c2 | 9ecdedab6344fc4cdb154763266b8e09627a71c3cc5574cf868158b541c259c2 |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2025-11.zip | 90 | 23735400405627d610123e3a43db3e98ae7addb93459cd670e65a7659a5f081b | 23735400405627d610123e3a43db3e98ae7addb93459cd670e65a7659a5f081b |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2025-12.zip | 93 | 35318b789f020b0e04c9043112480743855554e52e1d188437cbdaa67246d51d | 35318b789f020b0e04c9043112480743855554e52e1d188437cbdaa67246d51d |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2026-01.zip | 93 | fcdc796484f395830d418588a34a26baed8849dbef0ff2b56173247e493ff51f | fcdc796484f395830d418588a34a26baed8849dbef0ff2b56173247e493ff51f |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2026-02.zip | 84 | 80df1dd669dc1e3afc360c9da8b9a949a127fce088eedbf5bf708bd37b0a1f58 | 80df1dd669dc1e3afc360c9da8b9a949a127fce088eedbf5bf708bd37b0a1f58 |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2026-03.zip | 93 | 5c069d5e9597a44fd0e213395082e59ff223fb99c9eab3a2a5a2a5622ba7867c | 5c069d5e9597a44fd0e213395082e59ff223fb99c9eab3a2a5a2a5622ba7867c |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2026-04.zip | 90 | 51cdeb4de7d5ef1d4eece80b6115e391bdf7a2d0803bf9ad8371ab23340b22d3 | 51cdeb4de7d5ef1d4eece80b6115e391bdf7a2d0803bf9ad8371ab23340b22d3 |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2026-05.zip | 93 | 445b65fd6b17bfcfb5e4d035db29fad34f729fa078f0449024db42621be84e6e | 445b65fd6b17bfcfb5e4d035db29fad34f729fa078f0449024db42621be84e6e |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2026-06.zip | 90 | cff97ce688329592bccbbf5873b5c7021649e093f5f5806e332c5b4fb7fd6a00 | cff97ce688329592bccbbf5873b5c7021649e093f5f5806e332c5b4fb7fd6a00 |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2026-07.zip | 93 | e36fcc66f493d7d9ec348c852fc22e9f318c79cf7adae17398a3994ae0adc41e | e36fcc66f493d7d9ec348c852fc22e9f318c79cf7adae17398a3994ae0adc41e |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2026-08.zip | 93 | 7c108b3a02bd6dc7345ca7323e3a49664edcea0afdcf780ffb3b44762c45a964 | 7c108b3a02bd6dc7345ca7323e3a49664edcea0afdcf780ffb3b44762c45a964 |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2026-09.zip | 90 | 913cd31b8f924a06717a2fac17f3df6132c24ccded209eb3e4ae7d83e1b247f2 | 913cd31b8f924a06717a2fac17f3df6132c24ccded209eb3e4ae7d83e1b247f2 |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2026-10.zip | 93 | 9c09b0bc6d8a57da06c34ec41add7dc9917dcb45dd83f7393ab0b3c2a2c34e5e | 9c09b0bc6d8a57da06c34ec41add7dc9917dcb45dd83f7393ab0b3c2a2c34e5e |
| futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2026-11.zip | 90 | 984610400ab023b5f275c6cb8fcc748270d56738524f70809111349d462fe6d2 | 984610400ab023b5f275c6cb8fcc748270d56738524f70809111349d462fe6d2 |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-01.zip | 2976 | e2070d7dfd1ad7ade38589fdaa44366f9bd686fa750259a56b39111f7f49ae73 | e2070d7dfd1ad7ade38589fdaa44366f9bd686fa750259a56b39111f7f49ae73 |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-02.zip | 2688 | 75b92f4005f40dc8f9bb6ac2f48edef0e1fbd3d9603709b25355d11a76bde949 | 75b92f4005f40dc8f9bb6ac2f48edef0e1fbd3d9603709b25355d11a76bde949 |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-03.zip | 2976 | ae17d51ad99cc5b7498d9fdb591af40601d001af2f08a0e08c0ac1a514d11445 | ae17d51ad99cc5b7498d9fdb591af40601d001af2f08a0e08c0ac1a514d11445 |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-04.zip | 2880 | 4c5e24448a99a67756d6c692239a97b9ca7607088f0822ac2a38064afe31cd8e | 4c5e24448a99a67756d6c692239a97b9ca7607088f0822ac2a38064afe31cd8e |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-05.zip | 2976 | 3f281b71006c4675852627577e243106492976f1ed8bf63cb477d6c2c587b73c | 3f281b71006c4675852627577e243106492976f1ed8bf63cb477d6c2c587b73c |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-06.zip | 2880 | 38e4a053cd454454fbd59071a7d83e1c2300cbf33244b2c7b1c8e43b0001e70c | 38e4a053cd454454fbd59071a7d83e1c2300cbf33244b2c7b1c8e43b0001e70c |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-07.zip | 2976 | fde0f69099200a5c7a9e2df29c4a30192887dee417cc27b75b78ac156b82ce7e | fde0f69099200a5c7a9e2df29c4a30192887dee417cc27b75b78ac156b82ce7e |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-08.zip | 2976 | be96bc6cc5a7ee230e6991641d997784c9c5fa8a416ef63d09cc39c722debb02 | be96bc6cc5a7ee230e6991641d997784c9c5fa8a416ef63d09cc39c722debb02 |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-09.zip | 2880 | b8c6bddf326809830bc5e21043222850699890ea0947d13d1fb98e13339191ca | b8c6bddf326809830bc5e21043222850699890ea0947d13d1fb98e13339191ca |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-10.zip | 2976 | e70fe6171cc61d01a915c7c7c22f325723c1d7d5216223472ed487f72d693524 | e70fe6171cc61d01a915c7c7c22f325723c1d7d5216223472ed487f72d693524 |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-11.zip | 2880 | 23040caa8960c13e0a4875504bb6042396b9fee5eef2ea08e12c5249f51d61df | 23040caa8960c13e0a4875504bb6042396b9fee5eef2ea08e12c5249f51d61df |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2025-12.zip | 2976 | a263be5b80c459621d1cd20018951289c64e08891b8425a1dd78c0ee1f490cea | a263be5b80c459621d1cd20018951289c64e08891b8425a1dd78c0ee1f490cea |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-01.zip | 2976 | 545a4a8f7ed9aefb9f4d785778f76ae4ce2679c2929a62c10899fee96dec82fc | 545a4a8f7ed9aefb9f4d785778f76ae4ce2679c2929a62c10899fee96dec82fc |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-02.zip | 2688 | d09bac6fc336d31e943427071bcbf448f024d3116255edbbe5c9646993f700fe | d09bac6fc336d31e943427071bcbf448f024d3116255edbbe5c9646993f700fe |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-03.zip | 2976 | 1ecf7fcaffea810ee26e66eac1e3aa2f1fdf4d71330ea2cb2c5e6c0195c964a5 | 1ecf7fcaffea810ee26e66eac1e3aa2f1fdf4d71330ea2cb2c5e6c0195c964a5 |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-04.zip | 2880 | ba9adf37ba8dc020618db953888cb9a6e1ccc4f1ae62c026b2d99ed66e92b853 | ba9adf37ba8dc020618db953888cb9a6e1ccc4f1ae62c026b2d99ed66e92b853 |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-05.zip | 2976 | 1df53032797db1ca7ab680d9aa726b6cd591e0b7ae0e13d6b5e1bbfd1bd04b8c | 1df53032797db1ca7ab680d9aa726b6cd591e0b7ae0e13d6b5e1bbfd1bd04b8c |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-06.zip | 2880 | 1380a9c33e1025bdd4bbe690fd1bb67e37ca8b57d50dfc2993ba36d9dc4a1c7d | 1380a9c33e1025bdd4bbe690fd1bb67e37ca8b57d50dfc2993ba36d9dc4a1c7d |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-07.zip | 2976 | b043676622c6abcf82eaa07d9c149028aead438636fba1ef97cd88bb6ce1bab4 | b043676622c6abcf82eaa07d9c149028aead438636fba1ef97cd88bb6ce1bab4 |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-08.zip | 2976 | c46dee1dac1460f9b0067175e282c98fd2b2e7506ae4d35f0a644d3c07b174fb | c46dee1dac1460f9b0067175e282c98fd2b2e7506ae4d35f0a644d3c07b174fb |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-09.zip | 2880 | 0d452e884c1bdd20bbb414b8feab30753e8e9ebef3e8c821d8a54eef48859cd0 | 0d452e884c1bdd20bbb414b8feab30753e8e9ebef3e8c821d8a54eef48859cd0 |
| spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-10.zip | 2976 | c361adf2edd04bd8231226c4bbc0db2b4eed7bd9de7ff17db07f275bc8c49846 | c361adf2edd04bd8231226c4bbc0db2b4eed7bd9de7ff17db07f275bc8c49846 |
| https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11.zip | 0 | — | HTTP 404 |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-01.zip | 2976 | e4583eaeb9f60a36f51edc0c420c5dae46ada08a95a2e187cc37a6d4ca01da2c | e4583eaeb9f60a36f51edc0c420c5dae46ada08a95a2e187cc37a6d4ca01da2c |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-02.zip | 2688 | 0ffea7062a8ddcce2cc352a37f0329cdb172cab2128da90f00d4e4faa276e70b | 0ffea7062a8ddcce2cc352a37f0329cdb172cab2128da90f00d4e4faa276e70b |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-03.zip | 2976 | b85a8fdf1e969d04b4035672b2f3e04e42dfbadf2697e103f1ce8556c9df33ba | b85a8fdf1e969d04b4035672b2f3e04e42dfbadf2697e103f1ce8556c9df33ba |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-04.zip | 2880 | e0425f5d963857b2a66ed2a5a8da635182633a33d8388c723fe9e255ae9e783a | e0425f5d963857b2a66ed2a5a8da635182633a33d8388c723fe9e255ae9e783a |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-05.zip | 2976 | 08a8b62945c67b1c6cb7852290865421033e6b629585d222d0120927938b3c0e | 08a8b62945c67b1c6cb7852290865421033e6b629585d222d0120927938b3c0e |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-06.zip | 2880 | 9cf0b46281a62106d755ca9ee79b91b456dd71fad45f9e63d967f1e59fe44955 | 9cf0b46281a62106d755ca9ee79b91b456dd71fad45f9e63d967f1e59fe44955 |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-07.zip | 2976 | 474a1539ea3341ecd1225144d447a0e465a5bdf104a773d1466b2a69b9b285a9 | 474a1539ea3341ecd1225144d447a0e465a5bdf104a773d1466b2a69b9b285a9 |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-08.zip | 2976 | 22be96c56c387830ba231b125faef3d5dca790d5bba400be1c7943e76828859f | 22be96c56c387830ba231b125faef3d5dca790d5bba400be1c7943e76828859f |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-09.zip | 2880 | a13d3ec67f1d3a3a0f64958c0ebf44408f586c0763b98ad61d5a053b38e4140b | a13d3ec67f1d3a3a0f64958c0ebf44408f586c0763b98ad61d5a053b38e4140b |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-10.zip | 2976 | 791ea1d15568f9654251e133166b5811ed9dd2a870d0430a1f770ae1d4be9634 | 791ea1d15568f9654251e133166b5811ed9dd2a870d0430a1f770ae1d4be9634 |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-11.zip | 2880 | c990b42346cfa801272495c3eab589298df0f53df7bf503b64c6407c8148e87e | c990b42346cfa801272495c3eab589298df0f53df7bf503b64c6407c8148e87e |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-12.zip | 2976 | 976ec3149859d3dfcb1fad77e61765fa54e515b16191c0acc068c68a8410f344 | 976ec3149859d3dfcb1fad77e61765fa54e515b16191c0acc068c68a8410f344 |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-01.zip | 2976 | 447a9db9356fac7d162cf485d5ac4488a587dc053ac0a59f35f24cae84e6403d | 447a9db9356fac7d162cf485d5ac4488a587dc053ac0a59f35f24cae84e6403d |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-02.zip | 2688 | 71de116aeb4643bad5eba4537673f1b1aea22f33064780bf6fa636429f63415a | 71de116aeb4643bad5eba4537673f1b1aea22f33064780bf6fa636429f63415a |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-03.zip | 2976 | 8070870b512ab7c312329a7fc1a45217fc7aff5ed7bbb4f805d96caf7c99fd5d | 8070870b512ab7c312329a7fc1a45217fc7aff5ed7bbb4f805d96caf7c99fd5d |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-04.zip | 2880 | d9974b77eb5b1b37c1b6b82f064a4edbb8c0b2a0531fbee487e3a34e519da6be | d9974b77eb5b1b37c1b6b82f064a4edbb8c0b2a0531fbee487e3a34e519da6be |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-05.zip | 2976 | 3db40bf90a856aa0977bcac53c46750c174b58c9e0a438ea9803948e81d42260 | 3db40bf90a856aa0977bcac53c46750c174b58c9e0a438ea9803948e81d42260 |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-06.zip | 2880 | d4d7c7087b6813c219c39c1cfcb7b3f5c493551b94d33a8d7c6ee0b7201f010a | d4d7c7087b6813c219c39c1cfcb7b3f5c493551b94d33a8d7c6ee0b7201f010a |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-07.zip | 2976 | 6d35d18663150fc242eec9fb2f4d3ed220081c849994020f728e93556f7a9f50 | 6d35d18663150fc242eec9fb2f4d3ed220081c849994020f728e93556f7a9f50 |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-08.zip | 2976 | 468f78cf3a11df085e538ae44edfe73ad9bf69ba8ab7bed83788aad26ad538bb | 468f78cf3a11df085e538ae44edfe73ad9bf69ba8ab7bed83788aad26ad538bb |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-09.zip | 2880 | 1dc572ea53979b37c55d950b2a8ad337eb3846cdcfd85864a609c70c526d934a | 1dc572ea53979b37c55d950b2a8ad337eb3846cdcfd85864a609c70c526d934a |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-10.zip | 2976 | 364819225740c57472bace9e2199ad02a581c9dad815994efaac1df10cfe19d2 | 364819225740c57472bace9e2199ad02a581c9dad815994efaac1df10cfe19d2 |
| futures/um/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11.zip | 2880 | 728a097b83370d36c3c286e3d8f8211e791b79c9939bfcce780adfe41bbe95fb | 728a097b83370d36c3c286e3d8f8211e791b79c9939bfcce780adfe41bbe95fb |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2025-01.zip | 2976 | 02ac8bfa8a8c32306225e6d04bf6189cb237339827e431db1c5838f7c0e6e8ac | 02ac8bfa8a8c32306225e6d04bf6189cb237339827e431db1c5838f7c0e6e8ac |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2025-02.zip | 2688 | cbd79047a93c0da8cc0d65c332e294e7a7bce6c578e51c395496d1587ad90bd5 | cbd79047a93c0da8cc0d65c332e294e7a7bce6c578e51c395496d1587ad90bd5 |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2025-03.zip | 2976 | c56f28b224f852f4f853a71a4fb64c0ef05c26d6a29ef6da418e9d53c7ab0ab3 | c56f28b224f852f4f853a71a4fb64c0ef05c26d6a29ef6da418e9d53c7ab0ab3 |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2025-04.zip | 2880 | 332984b8e18ee1fc1754bd5c4d0150178f6210c307f9e7f5c3ed53eee9e9f8f7 | 332984b8e18ee1fc1754bd5c4d0150178f6210c307f9e7f5c3ed53eee9e9f8f7 |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2025-05.zip | 2976 | 296b37bc68858b95bd3539d719248e58d8ec6c8e235973347345464ef3ae57f3 | 296b37bc68858b95bd3539d719248e58d8ec6c8e235973347345464ef3ae57f3 |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2025-06.zip | 2880 | 7c00d65dfe34ff4b827eb7114cd49f2f9f4d98c83184239bb026f07ff283882c | 7c00d65dfe34ff4b827eb7114cd49f2f9f4d98c83184239bb026f07ff283882c |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2025-07.zip | 2976 | 19fde029639891833a27c004c47cdcb98f7b311aad095b0f85ab87b4d57f9666 | 19fde029639891833a27c004c47cdcb98f7b311aad095b0f85ab87b4d57f9666 |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2025-08.zip | 2976 | 4dcc2e51560970209f3d32abb63e37bff8844d14bf794efa573eb94b90545db8 | 4dcc2e51560970209f3d32abb63e37bff8844d14bf794efa573eb94b90545db8 |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2025-09.zip | 2880 | 0c77f786a0317e1aa6338650c80399776f34cc7f8355d224a064bc3d13252c5a | 0c77f786a0317e1aa6338650c80399776f34cc7f8355d224a064bc3d13252c5a |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2025-10.zip | 2976 | ada018a0ddadeab9fec06d23c08f0170b4adcc0e7f034c3681c4bff146aeda1b | ada018a0ddadeab9fec06d23c08f0170b4adcc0e7f034c3681c4bff146aeda1b |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2025-11.zip | 2880 | b974723dec5de330e44ca5b06ff939c1e527576e55a29fb96a79e20b78b7bf87 | b974723dec5de330e44ca5b06ff939c1e527576e55a29fb96a79e20b78b7bf87 |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2025-12.zip | 2976 | d7b97016f6cf3cfa9874b198d4717191272432d6d7a3a3e300f971d89fca1903 | d7b97016f6cf3cfa9874b198d4717191272432d6d7a3a3e300f971d89fca1903 |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2026-01.zip | 2976 | 9e277131204750aae047f100ade4b4be9b3f51b0d777b31def433662f1fae5c5 | 9e277131204750aae047f100ade4b4be9b3f51b0d777b31def433662f1fae5c5 |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2026-02.zip | 2688 | 9e87e1761516b9e10df0cddf2e15b4ca80b365bfa4af7656a9fc87cac8e5823b | 9e87e1761516b9e10df0cddf2e15b4ca80b365bfa4af7656a9fc87cac8e5823b |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2026-03.zip | 2976 | d30d71f35e0935783bedadcbc905537153c1e8980c1336a7c0403be12ba73762 | d30d71f35e0935783bedadcbc905537153c1e8980c1336a7c0403be12ba73762 |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2026-04.zip | 2880 | 33705554d287908f5cd1607f60199527296968ad3bf2cf4679fcd29588291678 | 33705554d287908f5cd1607f60199527296968ad3bf2cf4679fcd29588291678 |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2026-05.zip | 2976 | 9d7c758d9a893ffcae84bc8f3dd277501f6de7ee674c52fd2d2da31adb237241 | 9d7c758d9a893ffcae84bc8f3dd277501f6de7ee674c52fd2d2da31adb237241 |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2026-06.zip | 2784 | 1130c89f3790d0565ac6095ef12995afab85f20db98ab5aa275eb6375fd6c8c1 | 1130c89f3790d0565ac6095ef12995afab85f20db98ab5aa275eb6375fd6c8c1 |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2026-07.zip | 2976 | 7f72019a0c2fe9c080277f99773d7feb86ef841d3b2320c2c1ad5df04fe3e424 | 7f72019a0c2fe9c080277f99773d7feb86ef841d3b2320c2c1ad5df04fe3e424 |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2026-08.zip | 2976 | 57e17a928a82f32cec0a524d629a8cd6cf3353724de2ff713f0084089c39e99e | 57e17a928a82f32cec0a524d629a8cd6cf3353724de2ff713f0084089c39e99e |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2026-09.zip | 2880 | aacf28dd56ad9afa4454e3c6f1b0beef1528e67acacd9267821b7329f6ed1f2a | aacf28dd56ad9afa4454e3c6f1b0beef1528e67acacd9267821b7329f6ed1f2a |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2026-10.zip | 2976 | de80b55c2e4d36b5a634a245299fc9e0843b23f68b64e6f61be410a3cfcb81f4 | de80b55c2e4d36b5a634a245299fc9e0843b23f68b64e6f61be410a3cfcb81f4 |
| futures/um/monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2026-11.zip | 2880 | deb04d52947d2ede973b56dd438ca6625b8e96d3d2ef2e9d331da0de9c39ff35 | deb04d52947d2ede973b56dd438ca6625b8e96d3d2ef2e9d331da0de9c39ff35 |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2025-01.zip | 93 | 88c95b99d2784a7baac529fe578563d7e05038a1b8a498b2f59bf81b216fee20 | 88c95b99d2784a7baac529fe578563d7e05038a1b8a498b2f59bf81b216fee20 |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2025-02.zip | 84 | 9e116dd6754484a19ecc41ced40b8dfa7f62c33d41cdc3317336b1e1f043767f | 9e116dd6754484a19ecc41ced40b8dfa7f62c33d41cdc3317336b1e1f043767f |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2025-03.zip | 93 | 62464a8bfb7ba515628acb76d3e2172d33b88805faa2e701a22537c51a17d139 | 62464a8bfb7ba515628acb76d3e2172d33b88805faa2e701a22537c51a17d139 |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2025-04.zip | 90 | 7db62cb5e9f32397dacabb3d571b96397024bda3810bde0799c90f61cb773679 | 7db62cb5e9f32397dacabb3d571b96397024bda3810bde0799c90f61cb773679 |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2025-05.zip | 93 | 996aff38f046b50510301532ac5cbdca115afca971c49cb548f50e5d70e18d99 | 996aff38f046b50510301532ac5cbdca115afca971c49cb548f50e5d70e18d99 |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2025-06.zip | 90 | ae7ca242249ca3df06d1222a0c264fe83b18c4b2c19fe656e864f7d081d5e198 | ae7ca242249ca3df06d1222a0c264fe83b18c4b2c19fe656e864f7d081d5e198 |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2025-07.zip | 93 | 5f2d840c5669ca946529c33f6df32433c5d0cd973eb4adfd40459270c460e7f8 | 5f2d840c5669ca946529c33f6df32433c5d0cd973eb4adfd40459270c460e7f8 |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2025-08.zip | 93 | c3fca21c71afb4962e89f8e3d84afe5832019ed8f570ee7c7c299f2436a28b62 | c3fca21c71afb4962e89f8e3d84afe5832019ed8f570ee7c7c299f2436a28b62 |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2025-09.zip | 90 | 2fa09df245aadc73cf43f837a72c3009fcd7d10c8c4e3db48b2d1021c331841a | 2fa09df245aadc73cf43f837a72c3009fcd7d10c8c4e3db48b2d1021c331841a |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2025-10.zip | 93 | 1ae86c5fb1f15d8792906b746cc7598ebe7e6e7194b74501db79c874e37d7e14 | 1ae86c5fb1f15d8792906b746cc7598ebe7e6e7194b74501db79c874e37d7e14 |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2025-11.zip | 90 | a3a8abb219373ec1e02e8d1a47015665d180d6130cfe1df71d2fa8fc9de59e59 | a3a8abb219373ec1e02e8d1a47015665d180d6130cfe1df71d2fa8fc9de59e59 |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2025-12.zip | 93 | ef9e84f53a5fa07702958c8700077c8be0a90ec8b3e25110f5611109c3c0090c | ef9e84f53a5fa07702958c8700077c8be0a90ec8b3e25110f5611109c3c0090c |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2026-01.zip | 93 | 830cf7797ea6ecdc554ac2d9047a141df1a6a544f4ea58e7028227930462b139 | 830cf7797ea6ecdc554ac2d9047a141df1a6a544f4ea58e7028227930462b139 |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2026-02.zip | 84 | e445f00c81a7fa8361d99b3660f24b4f58e5d952fe301d70bbc72c319bc01a77 | e445f00c81a7fa8361d99b3660f24b4f58e5d952fe301d70bbc72c319bc01a77 |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2026-03.zip | 93 | 9f5625846c503a1e94fcdecd2deb37dc8852e341add353fa48c2b9a0cc70df6a | 9f5625846c503a1e94fcdecd2deb37dc8852e341add353fa48c2b9a0cc70df6a |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2026-04.zip | 90 | 86160f455478a8b262d96d1516f583355e6e0cec7beeb5784e69dda76f599e98 | 86160f455478a8b262d96d1516f583355e6e0cec7beeb5784e69dda76f599e98 |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2026-05.zip | 93 | ff926ad3fc48493c26c85af16620b19c695cc1854faa1e7f0ea2ab9fdafc2084 | ff926ad3fc48493c26c85af16620b19c695cc1854faa1e7f0ea2ab9fdafc2084 |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2026-06.zip | 90 | cc6fb028a811bc423b711f6b89de067bf92a2eda61303e1ce0b219b5d3210e47 | cc6fb028a811bc423b711f6b89de067bf92a2eda61303e1ce0b219b5d3210e47 |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2026-07.zip | 93 | ece7f6c64d0e45fbd64929dec40bae525fe365381046e367de5ca0827bc623d3 | ece7f6c64d0e45fbd64929dec40bae525fe365381046e367de5ca0827bc623d3 |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2026-08.zip | 93 | 8b843307038b3aedf725b1342003cce39f9526451ed92f407ca80bc637487839 | 8b843307038b3aedf725b1342003cce39f9526451ed92f407ca80bc637487839 |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2026-09.zip | 90 | d1916b9181cf3507ad5a6522ac6587cd84a424941f1a2132ab887f768b5dd4de | d1916b9181cf3507ad5a6522ac6587cd84a424941f1a2132ab887f768b5dd4de |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2026-10.zip | 93 | 3aa5114f2e35dfd597354417de9bdb4622bf41e91e667169bd5366e6246e85bc | 3aa5114f2e35dfd597354417de9bdb4622bf41e91e667169bd5366e6246e85bc |
| futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2026-11.zip | 90 | 6ae184c75e02e5f3e58daa7d540d83a1dcbd56cc029d89070dc03830b2bc51bd | 6ae184c75e02e5f3e58daa7d540d83a1dcbd56cc029d89070dc03830b2bc51bd |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-01.zip | 2976 | 84bad649817269f4e97b6c567c5dd177a4e1d21921ce216798406bf5e2dc39bd | 84bad649817269f4e97b6c567c5dd177a4e1d21921ce216798406bf5e2dc39bd |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-02.zip | 2688 | 34f7721028e6a920fdfab4ba101f2ae36ad059928d2f778f062742f8281f7781 | 34f7721028e6a920fdfab4ba101f2ae36ad059928d2f778f062742f8281f7781 |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-03.zip | 2976 | d92f5ce9a31ba3110bedff7af9cd6e0708ebe1e02e139157ff29bdc22f01fc33 | d92f5ce9a31ba3110bedff7af9cd6e0708ebe1e02e139157ff29bdc22f01fc33 |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-04.zip | 2880 | 106eefead6ee2254283f6b6bc6e1e6d38d7f59bb386131323fefe97dcfffae34 | 106eefead6ee2254283f6b6bc6e1e6d38d7f59bb386131323fefe97dcfffae34 |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-05.zip | 2976 | cc6d10fe84ceafc6bc5a9d7364ec14d18408ddb7e19113a51dc987315566925b | cc6d10fe84ceafc6bc5a9d7364ec14d18408ddb7e19113a51dc987315566925b |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-06.zip | 2880 | 7b9b239a5a4954f9dbdc4e06e596075de0a3af6794952c5b1719d7efb3f60b09 | 7b9b239a5a4954f9dbdc4e06e596075de0a3af6794952c5b1719d7efb3f60b09 |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-07.zip | 2976 | 53df300524898205f202fc57338be2fea06fd4da2b1cc176c4de6952751176c5 | 53df300524898205f202fc57338be2fea06fd4da2b1cc176c4de6952751176c5 |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-08.zip | 2976 | f44311feba03aa7b9a81327060a58b60d738f932e73067a5f43caac804829054 | f44311feba03aa7b9a81327060a58b60d738f932e73067a5f43caac804829054 |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-09.zip | 2880 | d9246e0929570bcbae6fce12734c025bf407af3559a02cc99418aca04b02135d | d9246e0929570bcbae6fce12734c025bf407af3559a02cc99418aca04b02135d |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-10.zip | 2976 | ddb2b2851af41e31794d00d663571523a1709b631fd7444933824cb9ad5edd85 | ddb2b2851af41e31794d00d663571523a1709b631fd7444933824cb9ad5edd85 |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-11.zip | 2880 | 288889103766ff11ec404e74a92c1e1ceb0884e40d9f653922207dd566f35d20 | 288889103766ff11ec404e74a92c1e1ceb0884e40d9f653922207dd566f35d20 |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2025-12.zip | 2976 | b4270c918a02f78800b6390e94af525f29c8554d27cc13cf6b62537691476df8 | b4270c918a02f78800b6390e94af525f29c8554d27cc13cf6b62537691476df8 |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-01.zip | 2976 | f9b69306bb83aabdba848b7b0e39eae08ef06bce33a8e2df43e4e4d9319c28de | f9b69306bb83aabdba848b7b0e39eae08ef06bce33a8e2df43e4e4d9319c28de |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-02.zip | 2688 | 88c42f0ae1ce10df10784d00b692d59114ea3739464d2d0f1ce5a3a6726d5bf4 | 88c42f0ae1ce10df10784d00b692d59114ea3739464d2d0f1ce5a3a6726d5bf4 |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-03.zip | 2976 | 4db1d336066d4e3a89d53f4e2c8de009ee91944de20b4096d01cee73e04f5cf2 | 4db1d336066d4e3a89d53f4e2c8de009ee91944de20b4096d01cee73e04f5cf2 |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-04.zip | 2880 | c86b7752f8eb21a15a20b7197d0951a5ddb523628a6756daeece3dcb96ca2f7c | c86b7752f8eb21a15a20b7197d0951a5ddb523628a6756daeece3dcb96ca2f7c |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-05.zip | 2976 | 487c08d03a03d1ff7adac5d2d61b009165bd364e4ec44a0c5ca0dda44ef780b5 | 487c08d03a03d1ff7adac5d2d61b009165bd364e4ec44a0c5ca0dda44ef780b5 |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-06.zip | 2880 | be1199a81d8064fe6193f2993de58f75f4a57fd9ca11a5e8c7c7ba2ca50fa9ce | be1199a81d8064fe6193f2993de58f75f4a57fd9ca11a5e8c7c7ba2ca50fa9ce |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-07.zip | 2976 | d4742ef1a072a4662f371ddd56b4388fb2af68310c70831ccfadda89bd29b8c8 | d4742ef1a072a4662f371ddd56b4388fb2af68310c70831ccfadda89bd29b8c8 |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-08.zip | 2976 | 9fee5627c59a8eba386ea8574db136dced264ffb0c41e69975008a25d6e18ebb | 9fee5627c59a8eba386ea8574db136dced264ffb0c41e69975008a25d6e18ebb |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-09.zip | 2880 | 88bb25ae0989bc335a1a1eb0e661a32b3984369ff94b6e8db888a82e916b4b1f | 88bb25ae0989bc335a1a1eb0e661a32b3984369ff94b6e8db888a82e916b4b1f |
| spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-10.zip | 2976 | d7998e6cb9c3992b8862e66b5d665231aa4b63482cca9ee070a624e7e3e6f693 | d7998e6cb9c3992b8862e66b5d665231aa4b63482cca9ee070a624e7e3e6f693 |
| https://data.binance.vision/data/spot/monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11.zip | 0 | — | HTTP 404 |
| futures/um/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-12-01.zip | 96 | 2779291069aafd8b535ce607fdf24be40c47e49e8da6e64a1c894634ea481dc5 | 2779291069aafd8b535ce607fdf24be40c47e49e8da6e64a1c894634ea481dc5 |
| futures/um/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-12-02.zip | 96 | f86c4b041f84b0f81a715c849cb2665caaa4f3f1ef249b367c4674d72764bcbe | f86c4b041f84b0f81a715c849cb2665caaa4f3f1ef249b367c4674d72764bcbe |
| futures/um/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-12-03.zip | 96 | 56154162c39ff5e327afd1230097d3fcff0bab448c8ce88718b80c69dc5d79c4 | 56154162c39ff5e327afd1230097d3fcff0bab448c8ce88718b80c69dc5d79c4 |
| futures/um/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-12-04.zip | 96 | 6ad2be49e64c345d270fd572e09c2e017666c0df0ee61c2dd63e4f83eaabb4de | 6ad2be49e64c345d270fd572e09c2e017666c0df0ee61c2dd63e4f83eaabb4de |
| futures/um/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-12-05.zip | 96 | 9f7776acce9a9d8d34b2a4cd6cea20ef6ccdc22ca737fd8fdaf1f93c14a3158f | 9f7776acce9a9d8d34b2a4cd6cea20ef6ccdc22ca737fd8fdaf1f93c14a3158f |
| futures/um/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-12-06.zip | 96 | ee9f2efe0754cb7457b1ce0d58898932746914da814e984671a395b91dceba70 | ee9f2efe0754cb7457b1ce0d58898932746914da814e984671a395b91dceba70 |
| https://data.binance.vision/data/futures/um/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-12-07.zip | 0 | — | HTTP 404 |
| futures/um/daily/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2026-12-01.zip | 96 | b0a7e4f19262998debcb7982b3d158dc8902e7c5c7e3a2a853faec8ae6d666bf | b0a7e4f19262998debcb7982b3d158dc8902e7c5c7e3a2a853faec8ae6d666bf |
| futures/um/daily/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2026-12-02.zip | 96 | 1791de07358de12a7080cab53e58fa7936b84df43109650b9e444a7868054f68 | 1791de07358de12a7080cab53e58fa7936b84df43109650b9e444a7868054f68 |
| futures/um/daily/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2026-12-03.zip | 96 | 231334ed831feeb0fbef80f607b4c05d3c478aee1d21d093cb5ff8c4d71fb94c | 231334ed831feeb0fbef80f607b4c05d3c478aee1d21d093cb5ff8c4d71fb94c |
| futures/um/daily/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2026-12-04.zip | 96 | fd232a5765b51a139cef4b89c5c74f9de9b69da8a0d5b92e10261d0a8eac5c5f | fd232a5765b51a139cef4b89c5c74f9de9b69da8a0d5b92e10261d0a8eac5c5f |
| futures/um/daily/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2026-12-05.zip | 96 | 0675c1f0175302b0954d90bf3c052255170fd778de96c348ca8c672047b5ebf0 | 0675c1f0175302b0954d90bf3c052255170fd778de96c348ca8c672047b5ebf0 |
| futures/um/daily/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2026-12-06.zip | 96 | f447d6349e27f4804813ff30402a2915653828b12f10a444de6cddf8308c5f03 | f447d6349e27f4804813ff30402a2915653828b12f10a444de6cddf8308c5f03 |
| https://data.binance.vision/data/futures/um/daily/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2026-12-07.zip | 0 | — | HTTP 404 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-12-01.zip | 96 | 0782090eb54caefff7eef5cc009fda0411019225048c22f44140258aec9905c9 | 0782090eb54caefff7eef5cc009fda0411019225048c22f44140258aec9905c9 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-12-02.zip | 96 | 94a8be4e2f6a375a0e4d81e4717c3632b1500620aba6441ebb1604fe45970359 | 94a8be4e2f6a375a0e4d81e4717c3632b1500620aba6441ebb1604fe45970359 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-12-03.zip | 96 | a018e6d259435993af498f3bc8cba3e27c1e7c6a7e557d47d576cdc0549a1365 | a018e6d259435993af498f3bc8cba3e27c1e7c6a7e557d47d576cdc0549a1365 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-12-04.zip | 96 | ebe90f2ce4ff25a4af8d012ac94536d1c1651ef44a069ded558ec5692bbf202a | ebe90f2ce4ff25a4af8d012ac94536d1c1651ef44a069ded558ec5692bbf202a |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-12-05.zip | 96 | ff8083cb4b8549d2fc70450a1d608937567e46812bf67e7e27c89a9c7a92b7b5 | ff8083cb4b8549d2fc70450a1d608937567e46812bf67e7e27c89a9c7a92b7b5 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-12-06.zip | 96 | 43ce0f9d21d5feb3d7dfd65a12842bcd009df29a09dbcef05a771955681532f2 | 43ce0f9d21d5feb3d7dfd65a12842bcd009df29a09dbcef05a771955681532f2 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-12-07.zip | 96 | 0348d565180d35c9d9d8c1f619a31d77a104b46ddac82f11e1f3e9e79ceb3549 | 0348d565180d35c9d9d8c1f619a31d77a104b46ddac82f11e1f3e9e79ceb3549 |
| futures/um/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-12-01.zip | 96 | d05fb33a6a21e69a6b7395d80e0d6f7ab5725e7172b84dcc2b7264e7d099ea11 | d05fb33a6a21e69a6b7395d80e0d6f7ab5725e7172b84dcc2b7264e7d099ea11 |
| futures/um/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-12-02.zip | 96 | f2c206c6d44df8811020ce755d781fb3273ab4752a48810a010c300006b140dd | f2c206c6d44df8811020ce755d781fb3273ab4752a48810a010c300006b140dd |
| futures/um/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-12-03.zip | 96 | 978aa8b554f15afc1773acfb5f59d74567d0b7568ded20ea3fc983cde386bb2d | 978aa8b554f15afc1773acfb5f59d74567d0b7568ded20ea3fc983cde386bb2d |
| futures/um/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-12-04.zip | 96 | 5add5f416ef61924679e7845c508bf73a5141469798c4b645e6ffb77aa3deb91 | 5add5f416ef61924679e7845c508bf73a5141469798c4b645e6ffb77aa3deb91 |
| futures/um/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-12-05.zip | 96 | 961056483a5d489add4fe1dc6f28ab6c52f49c196df50ef6eb5d864ab077d251 | 961056483a5d489add4fe1dc6f28ab6c52f49c196df50ef6eb5d864ab077d251 |
| futures/um/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-12-06.zip | 96 | f5768f25e18c735a389f91b11be776748ea89ca61f54ba117604aea9ccd75c8c | f5768f25e18c735a389f91b11be776748ea89ca61f54ba117604aea9ccd75c8c |
| https://data.binance.vision/data/futures/um/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-12-07.zip | 0 | — | HTTP 404 |
| futures/um/daily/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2026-12-01.zip | 96 | 79ad02f9a1dc5b4fdb855085a5a91b43cab6b7f8d682185b26713e770b1e1592 | 79ad02f9a1dc5b4fdb855085a5a91b43cab6b7f8d682185b26713e770b1e1592 |
| futures/um/daily/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2026-12-02.zip | 96 | 1ac244993a84f62f1e4279392e0486fe22fe957de07509f1269b71d5fb42c94a | 1ac244993a84f62f1e4279392e0486fe22fe957de07509f1269b71d5fb42c94a |
| futures/um/daily/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2026-12-03.zip | 96 | 5e97fec8485cea895fd06d442e504d46128e8a6bf95ac5dc51f6b7c0ce019d7f | 5e97fec8485cea895fd06d442e504d46128e8a6bf95ac5dc51f6b7c0ce019d7f |
| futures/um/daily/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2026-12-04.zip | 96 | 275b6a68f57dfe61adf5f47ae6436b09f6ae3084ce4bc6a9b42e728bbcf4db23 | 275b6a68f57dfe61adf5f47ae6436b09f6ae3084ce4bc6a9b42e728bbcf4db23 |
| futures/um/daily/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2026-12-05.zip | 96 | a23ade031cd054b407cc12cb647debe6776695cb0d796088a25dc62859d23fbd | a23ade031cd054b407cc12cb647debe6776695cb0d796088a25dc62859d23fbd |
| futures/um/daily/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2026-12-06.zip | 96 | 7182f79afcdcdf937f08fb9e95ffd554e6aa6e75f2f0c87299f3423bd032512e | 7182f79afcdcdf937f08fb9e95ffd554e6aa6e75f2f0c87299f3423bd032512e |
| https://data.binance.vision/data/futures/um/daily/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2026-12-07.zip | 0 | — | HTTP 404 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-12-01.zip | 96 | 1aa2b20c538e4a418e9d676a10ddff9f1c329154c6fdb5dd830edaf20a58db26 | 1aa2b20c538e4a418e9d676a10ddff9f1c329154c6fdb5dd830edaf20a58db26 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-12-02.zip | 96 | f5e48bc769f0758b171663d42be41ee2867d5bcf0f01e3a641b7ced2f525a028 | f5e48bc769f0758b171663d42be41ee2867d5bcf0f01e3a641b7ced2f525a028 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-12-03.zip | 96 | d2cf7663c477e6a3cb58c3cb29c4b2f53367df68fdcbeae1d82fc01301fabf1c | d2cf7663c477e6a3cb58c3cb29c4b2f53367df68fdcbeae1d82fc01301fabf1c |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-12-04.zip | 96 | e90a5ba15e548f7d3e115a88a3985fb1687703337bc96e8b4d817e6be1c91781 | e90a5ba15e548f7d3e115a88a3985fb1687703337bc96e8b4d817e6be1c91781 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-12-05.zip | 96 | d73c45a3e9bf5d7bfd3946b15ada2317282244a8044a8e1cba00fc6acd7370e4 | d73c45a3e9bf5d7bfd3946b15ada2317282244a8044a8e1cba00fc6acd7370e4 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-12-06.zip | 96 | 9695a6b06d7f25907b1f42790ffb3f365252eaefea13b5ce2f1f07307217a3e2 | 9695a6b06d7f25907b1f42790ffb3f365252eaefea13b5ce2f1f07307217a3e2 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-12-07.zip | 96 | 2b5d66c64a654093e764f7edb2372308cc12d67bc0b101ebe32900e6d45e001c | 2b5d66c64a654093e764f7edb2372308cc12d67bc0b101ebe32900e6d45e001c |
| futures/um/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-2025-01.zip | 744 | 9ebc05c9b3d5ab3591edf65bc5c7e5dbc2f96c1efc4adc4ea198c651a99a41b1 | 9ebc05c9b3d5ab3591edf65bc5c7e5dbc2f96c1efc4adc4ea198c651a99a41b1 |
| futures/um/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-2025-07.zip | 744 | 3f471677b97cd3c5c21e9c1420bd7d58c1fe4041a3d2e195369277298ca01ea2 | 3f471677b97cd3c5c21e9c1420bd7d58c1fe4041a3d2e195369277298ca01ea2 |
| futures/um/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-2026-01.zip | 744 | 6c15ac5fd895f26bf8e12b99df6ab9aff637dc94b37128e92c75c19887d0e3b3 | 6c15ac5fd895f26bf8e12b99df6ab9aff637dc94b37128e92c75c19887d0e3b3 |
| futures/um/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-2026-07.zip | 744 | a09f135066ace6925ce051ddbbdd4345c103423fbe35d32b568942de978dcc7c | a09f135066ace6925ce051ddbbdd4345c103423fbe35d32b568942de978dcc7c |
| futures/um/monthly/klines/BTCUSDT/4h/BTCUSDT-4h-2025-01.zip | 186 | 083b54f2b4d9aeece598eaa98a90ee7a6338492dac9703243ff76e3ca2855d1e | 083b54f2b4d9aeece598eaa98a90ee7a6338492dac9703243ff76e3ca2855d1e |
| futures/um/monthly/klines/BTCUSDT/4h/BTCUSDT-4h-2025-07.zip | 186 | 5677e7817f6fde164d19e7f9870edc740ba96af4e341a4fff53dff2660e8bf73 | 5677e7817f6fde164d19e7f9870edc740ba96af4e341a4fff53dff2660e8bf73 |
| futures/um/monthly/klines/BTCUSDT/4h/BTCUSDT-4h-2026-01.zip | 186 | 3d3709c48cb4fe637e797baeef36334cc6faded93d5c0f54e727e9e2bd2d1b3b | 3d3709c48cb4fe637e797baeef36334cc6faded93d5c0f54e727e9e2bd2d1b3b |
| futures/um/monthly/klines/BTCUSDT/4h/BTCUSDT-4h-2026-07.zip | 186 | 2fff352c045efe78b52785b2dc6d6107ce63c435c5eec9e28f2c247e110afde0 | 2fff352c045efe78b52785b2dc6d6107ce63c435c5eec9e28f2c247e110afde0 |
| futures/um/monthly/klines/ETHUSDT/1h/ETHUSDT-1h-2025-01.zip | 744 | 99928eb8fdc5d565d317b0e9685e07fc5f9487510a39b8675d7374cfdfcbec82 | 99928eb8fdc5d565d317b0e9685e07fc5f9487510a39b8675d7374cfdfcbec82 |
| futures/um/monthly/klines/ETHUSDT/1h/ETHUSDT-1h-2025-07.zip | 744 | e9c3dcdc09de72386d465800c665169c9bb011f35d350f9ba9bc7b4d7a69876a | e9c3dcdc09de72386d465800c665169c9bb011f35d350f9ba9bc7b4d7a69876a |
| futures/um/monthly/klines/ETHUSDT/1h/ETHUSDT-1h-2026-01.zip | 744 | d710e68cf0dc90759814647dff64be482b4ddd05bf332adb73126885cb2979d7 | d710e68cf0dc90759814647dff64be482b4ddd05bf332adb73126885cb2979d7 |
| futures/um/monthly/klines/ETHUSDT/1h/ETHUSDT-1h-2026-07.zip | 744 | 2036043c65c50a1d9c817db4c93db0c97366851d7cc972efb8c5e951cb3b5cdd | 2036043c65c50a1d9c817db4c93db0c97366851d7cc972efb8c5e951cb3b5cdd |
| futures/um/monthly/klines/ETHUSDT/4h/ETHUSDT-4h-2025-01.zip | 186 | c63b0fcfa075cfc73758db91937c52cc210e296bbeab43fb5dec3c72e9e46309 | c63b0fcfa075cfc73758db91937c52cc210e296bbeab43fb5dec3c72e9e46309 |
| futures/um/monthly/klines/ETHUSDT/4h/ETHUSDT-4h-2025-07.zip | 186 | 20a105ae46235428b1107c11720461665a27c793ab6c3bfc2b092afcba6a8ce0 | 20a105ae46235428b1107c11720461665a27c793ab6c3bfc2b092afcba6a8ce0 |
| futures/um/monthly/klines/ETHUSDT/4h/ETHUSDT-4h-2026-01.zip | 186 | 6100788ed587d7567e1b7f582ac00d762ba74e87034c5854039741d3200bdc6f | 6100788ed587d7567e1b7f582ac00d762ba74e87034c5854039741d3200bdc6f |
| futures/um/monthly/klines/ETHUSDT/4h/ETHUSDT-4h-2026-07.zip | 186 | 4016f7b59a8067b5ca373c1ecaa25fbe7c6abb96e49616944cf16d4a2da3e9e0 | 4016f7b59a8067b5ca373c1ecaa25fbe7c6abb96e49616944cf16d4a2da3e9e0 |
| rest/klines/BTCUSDT/15m/1796601600000_1796687999999.json | 96 | c461264dbee7453bdc20734ad70abde1ea96c93751d1fffd7c34a211f7776dd0 | — |
| futures/um/daily/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2026-06-29.zip | 96 | 4770a25925ea327d42486504061fbd3e4abbd7a80abd0de1cdf3fad247046f67 | 4770a25925ea327d42486504061fbd3e4abbd7a80abd0de1cdf3fad247046f67 |
| rest/markPriceKlines/BTCUSDT/15m/1796601600000_1796687999999.json | 96 | a48cc1931aae3820bd280572f764c68afa50d81bb00a827a07bc806afeb0f678 | — |
| rest/fundingRate/BTCUSDT/15m/1796083200000_1796659260000.json | 21 | 230e30e491e0fc23e7a97695b120189b2d8508c58e1b9fb8c3f1a78e698b52c7 | — |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-01.zip | 96 | 7fd85d370cfe9c0547d055c37ec340e7c45d720f8733bf3b7ae9d0323a10786a | 7fd85d370cfe9c0547d055c37ec340e7c45d720f8733bf3b7ae9d0323a10786a |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-02.zip | 96 | 68e219cdb461e6c2913a528f7bd4cc69287cc2b8d7500243d2e56e7e95a3b475 | 68e219cdb461e6c2913a528f7bd4cc69287cc2b8d7500243d2e56e7e95a3b475 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-03.zip | 96 | d2cb3dacc23b945e3807cc522700f520805dfeb9779f98d5e53eb7531c737580 | d2cb3dacc23b945e3807cc522700f520805dfeb9779f98d5e53eb7531c737580 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-04.zip | 96 | d468dd0cd250feb3cd2d8d62b5226135df133c86aac4eb9792af69d232bb0c5d | d468dd0cd250feb3cd2d8d62b5226135df133c86aac4eb9792af69d232bb0c5d |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-05.zip | 96 | 9d01856d0f417521685ac2ab28e0e45c82c9a98118f52ea418297e74e4d0dbff | 9d01856d0f417521685ac2ab28e0e45c82c9a98118f52ea418297e74e4d0dbff |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-06.zip | 96 | c0370968ba2386e1f8d6201918caa43909f44ee8bdfd6ae0833758acb969d134 | c0370968ba2386e1f8d6201918caa43909f44ee8bdfd6ae0833758acb969d134 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-07.zip | 96 | f2d617dba44399192ea35904b63afb6e4f6586e2ab8f032f53eaaf567a6a36f2 | f2d617dba44399192ea35904b63afb6e4f6586e2ab8f032f53eaaf567a6a36f2 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-08.zip | 96 | 70a4a6e3bbe52a4db8935953c8395fdb46903fd656588d84a8cb191dbf46a024 | 70a4a6e3bbe52a4db8935953c8395fdb46903fd656588d84a8cb191dbf46a024 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-09.zip | 96 | 948ed11e051a31c1d6b5db3ae437133a702063410c3ca5fa12b6af04120ac44c | 948ed11e051a31c1d6b5db3ae437133a702063410c3ca5fa12b6af04120ac44c |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-10.zip | 96 | 37bb9856076526e351fd42f17e673ade8dcea237811df7e53fda5fe23787a8df | 37bb9856076526e351fd42f17e673ade8dcea237811df7e53fda5fe23787a8df |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-11.zip | 96 | b6624010c3f27d4388531e122e0f4ca367a3ebf7acf240f732c953009b6f2da8 | b6624010c3f27d4388531e122e0f4ca367a3ebf7acf240f732c953009b6f2da8 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-12.zip | 96 | 465b84e000b4c8c4a7994371a147514095f5d9028b52696e8b402258978c30f9 | 465b84e000b4c8c4a7994371a147514095f5d9028b52696e8b402258978c30f9 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-13.zip | 96 | 75509367e6e693dcb889c4ae5977c9d277b4e14c565d90e742e779b9d3f901bd | 75509367e6e693dcb889c4ae5977c9d277b4e14c565d90e742e779b9d3f901bd |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-14.zip | 96 | 72133703dacbddcdd9fb88be4a3c0dd0364b8bde5c3a9fb89c0b08b06526149e | 72133703dacbddcdd9fb88be4a3c0dd0364b8bde5c3a9fb89c0b08b06526149e |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-15.zip | 96 | 58ffb6f2b549bcf87d56d0df5556c523dc01f88c0b2ae929c74bfb36d45ff0d8 | 58ffb6f2b549bcf87d56d0df5556c523dc01f88c0b2ae929c74bfb36d45ff0d8 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-16.zip | 96 | ba37927eb2a1ca3c6bcaf95a62654d6a68ca12212b8253bfa27bfe9b8e4cc6d1 | ba37927eb2a1ca3c6bcaf95a62654d6a68ca12212b8253bfa27bfe9b8e4cc6d1 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-17.zip | 96 | 26098cf04591d1e02bc5259500f1d47111a6c20adbed0abcfe1b03b32cf43918 | 26098cf04591d1e02bc5259500f1d47111a6c20adbed0abcfe1b03b32cf43918 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-18.zip | 96 | 226faf7d9c52069ade6ad562386e1f23f6c6cfc1c296e69680ccbef94ac187b7 | 226faf7d9c52069ade6ad562386e1f23f6c6cfc1c296e69680ccbef94ac187b7 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-19.zip | 96 | 0f6573f944536fba33bb05761e1fa6030c16a69159411dec3e9947185fbfd736 | 0f6573f944536fba33bb05761e1fa6030c16a69159411dec3e9947185fbfd736 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-20.zip | 96 | b085c06d206183556cb4f9e60d1cbf56adf4de30969b8d6e09220fa7929a382c | b085c06d206183556cb4f9e60d1cbf56adf4de30969b8d6e09220fa7929a382c |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-21.zip | 96 | fbf8562e295f1a1bf1faa752071686c43411d9f84cc9dd7fbb3385c3dbf18953 | fbf8562e295f1a1bf1faa752071686c43411d9f84cc9dd7fbb3385c3dbf18953 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-22.zip | 96 | 6cfe087b38623d2eaced763f6018fc83dc71216eed4abee1d17f86210b3b18f3 | 6cfe087b38623d2eaced763f6018fc83dc71216eed4abee1d17f86210b3b18f3 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-23.zip | 96 | 7fd95d1502ad2b9659cb759941f919f1db9551df1cb409aac3017e04b82c7b11 | 7fd95d1502ad2b9659cb759941f919f1db9551df1cb409aac3017e04b82c7b11 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-24.zip | 96 | ee2b02cdd5dcd1c6d7f81b23a978675bdcafcfca756295b60c82ac77b2e36241 | ee2b02cdd5dcd1c6d7f81b23a978675bdcafcfca756295b60c82ac77b2e36241 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-25.zip | 96 | 5e85f0d9c014c610ad3120e27cfd33ea1ecce09d455b6f3e135cf94026a3ae2d | 5e85f0d9c014c610ad3120e27cfd33ea1ecce09d455b6f3e135cf94026a3ae2d |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-26.zip | 96 | 76b1aa62d2b280ff1259b5b9efa94f4948a2b387d2ac375c6e69b2818202cc7e | 76b1aa62d2b280ff1259b5b9efa94f4948a2b387d2ac375c6e69b2818202cc7e |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-27.zip | 96 | 6b14d031e4323a4863161f07071586e2b47a5aa18ae0ca3e6b9dc89c5a2ca982 | 6b14d031e4323a4863161f07071586e2b47a5aa18ae0ca3e6b9dc89c5a2ca982 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-28.zip | 96 | e7a2bcb23693c17121cabe7f9d873587dcfbddaf083cfaa646b384d5218c2aca | e7a2bcb23693c17121cabe7f9d873587dcfbddaf083cfaa646b384d5218c2aca |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-29.zip | 96 | 3810fb23cf631514b98af897b42e7d2e601c3c4de55262bdc99d4525e114a144 | 3810fb23cf631514b98af897b42e7d2e601c3c4de55262bdc99d4525e114a144 |
| spot/daily/klines/BTCUSDT/15m/BTCUSDT-15m-2026-11-30.zip | 96 | 8b02ed0508815b8e9cf1466fef108d4c6ef3da6da180f5937ebbc79fa7d599e5 | 8b02ed0508815b8e9cf1466fef108d4c6ef3da6da180f5937ebbc79fa7d599e5 |
| rest/klines/BTCUSDT/1h/1796083200000_1796687999999.json | 168 | eea9b8dedfddda522fc22f6e66f02c4011f8bc480ff141005414c432372508c6 | — |
| rest/klines/BTCUSDT/4h/1796083200000_1796687999999.json | 42 | 2e716f993298ae0de942fee98a00ecc98f5955653a243d7839eda5a66c84e765 | — |
| rest/klines/ETHUSDT/15m/1796601600000_1796687999999.json | 96 | c5bf9cb2a54ed70cc0291908cbfb7efcad76680a310f5d85ef662be62dd00fd2 | — |
| futures/um/daily/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2026-06-29.zip | 96 | a1eafb326c64be20fb65ce6f1b4039ce963b8c720881863339e5f73e91316dac | a1eafb326c64be20fb65ce6f1b4039ce963b8c720881863339e5f73e91316dac |
| rest/markPriceKlines/ETHUSDT/15m/1796601600000_1796687999999.json | 96 | 67bdb53d293a0819799db09cff9eaad749405e7816ec092ebc583271f59e3df2 | — |
| rest/fundingRate/ETHUSDT/15m/1796083200000_1796659260000.json | 21 | 7117f85073b6a003b9e027c004fd9516c143bfa3a16605d34be1ea0d77ae8021 | — |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-01.zip | 96 | d3f92e198e64b9f56918700738aa31fbd4724a13cc661da58433e3c69ce09c1c | d3f92e198e64b9f56918700738aa31fbd4724a13cc661da58433e3c69ce09c1c |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-02.zip | 96 | 5b1a2b6ec177487daf8c97d8a5545cd4488f592dddf91aa948cd639b5fffefec | 5b1a2b6ec177487daf8c97d8a5545cd4488f592dddf91aa948cd639b5fffefec |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-03.zip | 96 | 50d6989b2471d7bebbcb663a0f030de7a5e07b1e5890c96e7bef3f3ae8dda0ae | 50d6989b2471d7bebbcb663a0f030de7a5e07b1e5890c96e7bef3f3ae8dda0ae |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-04.zip | 96 | cd9be6f878dc4acb14848df29503a6b79c8ec13b711d5462f42e4a015edb7485 | cd9be6f878dc4acb14848df29503a6b79c8ec13b711d5462f42e4a015edb7485 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-05.zip | 96 | 9c4de0c7e94a4ff209c9283085ff6ec4173771d7dbbd617f987b47e687736572 | 9c4de0c7e94a4ff209c9283085ff6ec4173771d7dbbd617f987b47e687736572 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-06.zip | 96 | 1cbb5dde0143c301bf6d115eb8896877ee7f56574c0be3bb0f69af5f35a68000 | 1cbb5dde0143c301bf6d115eb8896877ee7f56574c0be3bb0f69af5f35a68000 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-07.zip | 96 | c40cadb42e9961789c306371db198ac62deba5175d26e3d13b8e2b17c15198d2 | c40cadb42e9961789c306371db198ac62deba5175d26e3d13b8e2b17c15198d2 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-08.zip | 96 | 824245eb63fec8a6fe4ac55ef878a6cc861922e3fbb423889432338e653cfbc5 | 824245eb63fec8a6fe4ac55ef878a6cc861922e3fbb423889432338e653cfbc5 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-09.zip | 96 | b5b50c386a7dbb327d657ee912f6a2e94903483386a5a65c6ddaa9367d2129a1 | b5b50c386a7dbb327d657ee912f6a2e94903483386a5a65c6ddaa9367d2129a1 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-10.zip | 96 | e7f95d901681e2140a8e08bb719070c50f38ec2e7dfb1bd1f80d72336534bada | e7f95d901681e2140a8e08bb719070c50f38ec2e7dfb1bd1f80d72336534bada |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-11.zip | 96 | 7c935727d9a68836cf055a93818683f82a5a64dac2523bfbea75f2c2ba4785f3 | 7c935727d9a68836cf055a93818683f82a5a64dac2523bfbea75f2c2ba4785f3 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-12.zip | 96 | 670a7aa6ff12a3eba7218e70bb00fe09bcf4dcbe7a5c0e7d23870d3a59ffdd5f | 670a7aa6ff12a3eba7218e70bb00fe09bcf4dcbe7a5c0e7d23870d3a59ffdd5f |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-13.zip | 96 | 01d13b3cdec4b0af087f2d66bc3470f6400eb039f98ee46c4d2e8c973bf80833 | 01d13b3cdec4b0af087f2d66bc3470f6400eb039f98ee46c4d2e8c973bf80833 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-14.zip | 96 | 57908a9e92bfe3bc0a544954e3d3d4d77bbfe05444561e076edce12b0f038d73 | 57908a9e92bfe3bc0a544954e3d3d4d77bbfe05444561e076edce12b0f038d73 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-15.zip | 96 | 3d90abaeaca42c0d50ef9d1b3333059da64979684fcf80b4d7c0cde643efbe2c | 3d90abaeaca42c0d50ef9d1b3333059da64979684fcf80b4d7c0cde643efbe2c |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-16.zip | 96 | 0f750d8c1469b640bea6a53ddab50474f6a483714dae6cb486a818cb7f3d6c60 | 0f750d8c1469b640bea6a53ddab50474f6a483714dae6cb486a818cb7f3d6c60 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-17.zip | 96 | ea063d770d020241b2d6a02564cebcd0c2055c90585e194dc25cfbdb319b6121 | ea063d770d020241b2d6a02564cebcd0c2055c90585e194dc25cfbdb319b6121 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-18.zip | 96 | de9466c66fb9b8f39844703fd2a7376a5e182f8581906714ac2c46f412d3784d | de9466c66fb9b8f39844703fd2a7376a5e182f8581906714ac2c46f412d3784d |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-19.zip | 96 | 10a8296289e3aafcb1060afa480b0d910e0ce6217a44bb855e3f76ef7d131640 | 10a8296289e3aafcb1060afa480b0d910e0ce6217a44bb855e3f76ef7d131640 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-20.zip | 96 | 7f0a9591a035801a8a804afd80d6640c556adeecd3cbb7d17b7bfae6edfee1a7 | 7f0a9591a035801a8a804afd80d6640c556adeecd3cbb7d17b7bfae6edfee1a7 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-21.zip | 96 | a92d9ea9a88717ad30595775194beb7e0ed81f066f0744d9a8f7db045374ab7f | a92d9ea9a88717ad30595775194beb7e0ed81f066f0744d9a8f7db045374ab7f |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-22.zip | 96 | ee6c6f9a5ed5789a1e41da14fccfd3cf7ec98cc94fdc1cda916543941ec67787 | ee6c6f9a5ed5789a1e41da14fccfd3cf7ec98cc94fdc1cda916543941ec67787 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-23.zip | 96 | 49a3371ebe9bc08951cec1b509551a7cbd3932c2968e389b2c113584bfdda94a | 49a3371ebe9bc08951cec1b509551a7cbd3932c2968e389b2c113584bfdda94a |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-24.zip | 96 | 6f5989a23d6cba40b34f11270c0180ab98add2387084ed81cc4b6320fabc5cfb | 6f5989a23d6cba40b34f11270c0180ab98add2387084ed81cc4b6320fabc5cfb |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-25.zip | 96 | af83889b79bcb0f9cbc86e241dbe05c3c3a7aab3c48b69c7116d81c6b34ba781 | af83889b79bcb0f9cbc86e241dbe05c3c3a7aab3c48b69c7116d81c6b34ba781 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-26.zip | 96 | fee39b1c714b949199cc5c5905ae2849dafbade8eab7908ba9a370a2854a068d | fee39b1c714b949199cc5c5905ae2849dafbade8eab7908ba9a370a2854a068d |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-27.zip | 96 | ced5d7e6896a809e861703fa417a4292887345e1a1b25e529e1edbc3b0772f28 | ced5d7e6896a809e861703fa417a4292887345e1a1b25e529e1edbc3b0772f28 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-28.zip | 96 | d5de9461391a63e3f85178393eebbbe11fb4e157770bbb3976f2bf58234e241d | d5de9461391a63e3f85178393eebbbe11fb4e157770bbb3976f2bf58234e241d |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-29.zip | 96 | 6be3f09da2a8949f415a68d36cae05ee47966d789fae2a690ad0fb892f433954 | 6be3f09da2a8949f415a68d36cae05ee47966d789fae2a690ad0fb892f433954 |
| spot/daily/klines/ETHUSDT/15m/ETHUSDT-15m-2026-11-30.zip | 96 | 5524d701ce4b6ca7e69133405b3f300ca23ae94cf7b9b324444406fa257265e7 | 5524d701ce4b6ca7e69133405b3f300ca23ae94cf7b9b324444406fa257265e7 |
| rest/klines/ETHUSDT/1h/1796083200000_1796687999999.json | 168 | fffe49230ca4453479f18aa9718a8b487b72b9a961973b31ecd15a956a4f29eb | — |
| rest/klines/ETHUSDT/4h/1796083200000_1796687999999.json | 42 | 337f9ee379106a1591420e2d113a46100f711fa9e768398c622e014ff0bb86b7 | — |

</details>
