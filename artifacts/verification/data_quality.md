# Binance USDⓈ-M development data quality

UTC window **2020-01-01 through 2024-12-31**, inclusive. The Dev loader validates every open, close, funding event and exchange source timestamp before returning records.

| Symbol | 15m expected | Trade 15m actual | Mark 15m actual | Tradable 15m | 1H complete | 4H complete | Funding actual / expected | Funding alignment |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BTCUSDT | 175,392 | 175,392 | 175,390 | 175,390 | 43,848 | 10,962 | 5,481 / 5,481 | 100.000% |
| ETHUSDT | 175,392 | 175,392 | 175,390 | 175,390 | 43,848 | 10,962 | 5,481 / 5,481 | 100.000% |

## Coverage and gaps

Every absent interval remains untradable and retains null OHLCV. Higher-timeframe buckets require all constituent trade bars. Missing candles in all queried official sources establish unavailable historical coverage. The archive and REST responses alone do not establish the cause of an outage.

- BTCUSDT funding timestamp offsets: 2,403 rounded to their scheduled 8-hour boundary, maximum source delay 47 ms. Missing funding settlements: 0.
- BTCUSDT trade 15m: zero gaps.
- BTCUSDT mark 15m: 2020-01-19T13:15:00+00:00 through 2020-01-19T13:15:00+00:00 (1 missing opens).
- BTCUSDT mark 15m: 2023-11-10T03:45:00+00:00 through 2023-11-10T03:45:00+00:00 (1 missing opens).
- ETHUSDT funding timestamp offsets: 2,403 rounded to their scheduled 8-hour boundary, maximum source delay 47 ms. Missing funding settlements: 0.
- ETHUSDT trade 15m: zero gaps.
- ETHUSDT mark 15m: 2020-01-19T13:15:00+00:00 through 2020-01-19T13:15:00+00:00 (1 missing opens).
- ETHUSDT mark 15m: 2023-11-10T03:45:00+00:00 through 2023-11-10T03:45:00+00:00 (1 missing opens).

## Independent 1H / 4H reconciliation

Open, high, low, close, base volume and close timestamp were checked against native Binance futures intervals. UTC buckets close at the final constituent 15m close, with OHLCV available after that close.

- BTCUSDT 1h: 10 January/July archive months, 7,440 complete matched bars of 7,440 exchange rows. 0 unexplained differences, 0 documented volume differences and 0 missing reference bars. 0 reference bars overlapped incomplete 15m buckets.
- BTCUSDT native 4h volume exception at 2022-07-16 04:00 UTC. 15m rollup 62207.626, native 4h 62235.670; native 1h agrees with the 15m buckets for this interval. The engine uses the exact 15m rollup.
- BTCUSDT 4h: 10 January/July archive months, 1,860 complete matched bars of 1,860 exchange rows. 0 unexplained differences, 1 documented volume differences and 0 missing reference bars. 0 reference bars overlapped incomplete 15m buckets.
- ETHUSDT 1h: 10 January/July archive months, 7,440 complete matched bars of 7,440 exchange rows. 0 unexplained differences, 0 documented volume differences and 0 missing reference bars. 0 reference bars overlapped incomplete 15m buckets.
- ETHUSDT native 4h volume exception at 2022-07-16 04:00 UTC. 15m rollup 860777.704, native 4h 860899.086; native 1h agrees with the 15m buckets for this interval. The engine uses the exact 15m rollup.
- ETHUSDT 4h: 10 January/July archive months, 1,860 complete matched bars of 1,860 exchange rows. 0 unexplained differences, 1 documented volume differences and 0 missing reference bars. 0 reference bars overlapped incomplete 15m buckets.

## SHA-256 provenance

Raw manifest SHA-256: 5e9453b4d0f4907e7d48e38ed1c4d7df7dbd0ce9bd0b61fc40dd3a61f06b9eaa. All 424 listed payloads were rehashed, including 414 with official sidecars.

| Processed file | SHA-256 |
|---|---|
| BTCUSDT_15m.parquet | cc0f18178380f438ad3422fdc8d2ca7fdb2176861404d9d11eb38924d6291e09 |
| BTCUSDT_funding.parquet | bd40f4b0a09442014f6be26fdf8fa467d5c46cfad4a0a78499b4779106a0ae49 |
| BTCUSDT_1h.parquet | 2e8d045f6ad8355d7f96511b14cb3f5b0d8177e6252040a51d2a8396c0671fe1 |
| BTCUSDT_4h.parquet | ab4e2a10a3a6f55124cfadf3f43ddfd70c729ecc248b4c87f3dfa359596a3c96 |
| ETHUSDT_15m.parquet | 7bb9deed3529d72b1cce35ea2e3a57e378abe9300d9f2ac7d607991bfdff20b4 |
| ETHUSDT_funding.parquet | a96c358c75d738d71f11b5df767c57c4e64b41d20c20564bafd93154ffb318a8 |
| ETHUSDT_1h.parquet | 937342cff3910ff5e8bf5d523cbc140bb1c98c07cb454750cd696e154547c6ed |
| ETHUSDT_4h.parquet | f41e081ee8f74b74928720c1adb919c9b3c7d0b1982e51ee1f2884e3a973033d |

<details><summary>Verified raw archives and fallback responses</summary>

| Cache path | Rows | SHA-256 | Binance sidecar |
|---|---:|---|---|
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2020-01.zip | 2976 | 604e91a9db89202e87f10b610cf11d805a2a7915e28a07c53fc7d3921e384480 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2020-02.zip | 2784 | a89e0dfaf3bf187d4c86c0e96c2052110682f5980c370ece041184b4615b86d6 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2020-03.zip | 2976 | da4596277f7e914e04497d36a733722b42a6c84b5710734e4076d50c0a6675b0 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2020-04.zip | 2880 | ebfe6813862b72c33b9defbc32317b89c0b59e03ec7d8b1a6cf4ff161716c100 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2020-05.zip | 2976 | 8ef7d076102b7d7d5f0bbd6b0ac6b36d24c6194a4c51aa239ac68e614c1824b6 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2020-06.zip | 2880 | 5674187f592088659d55aaabc8d684ba8b504e5bc7f9863b2a79ad91d46d21c3 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2020-07.zip | 2976 | 82c2528648b7202e329e4eb42f59fa2972ee4f59ea4720139160a4e683535193 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2020-08.zip | 2976 | c3b8d9ff137e32f20b2793c4f7f7eed8bfd45648674f051cb51ce9e4ab366044 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2020-09.zip | 2880 | b23fd2d1b8d09f8d2b10308539bbc1023b29452f2ff5365fce5bb08b7888072a | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2020-10.zip | 2976 | 723f3a5297b718ac1ea766933c12042f422ceb43f3dbfb1430e0ea5f55fa1e39 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2020-11.zip | 2880 | 9442ac3d7c5aba02bfacfe0a35ce05756263e4f462a5a694941f27dfcd76f15d | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2020-12.zip | 2976 | c824e54aec2b63ace61d29166fcf12ac15729021b13bd1b5355f3825ecb50523 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2021-01.zip | 2976 | 3aa4530f2afd42d8cae441d2634e81a6d733a49fd33970c705afee325e4aee2c | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2021-02.zip | 2688 | f0c941a7ecf452a3448e4a8951948518dd47e51ad7158629d5efcf410431939f | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2021-03.zip | 2976 | d1c4cfa8137848dc3373753f8d0437eddf8db43b0e835efbc4a6da3af6935286 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2021-04.zip | 2880 | 124fab2a0fe7525a5e7b2a1dbb2b776ce12e6003770dd930a10bbd56db4cdc79 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2021-05.zip | 2976 | f7ef372e125f87339f45fffaa329ea386d9e8be74998577fd75f807a90abae16 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2021-06.zip | 2880 | 9853eae293ad9c5b4a1395fe6d5e6257bfd2ff27433c4ef00b0169b54853b7a2 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2021-07.zip | 2976 | 86ef554b5c3c392cff96180db24268d9273905f3e8c2ed4d5e63904b0d798096 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2021-08.zip | 2976 | f6e0c79d84839f34de1c41993624b76b1c738101cf39622d31c926300681fc5a | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2021-09.zip | 2880 | 5c74e804831937235287f424a0c34eddf525b3a366249037a34288c69b2cc6ed | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2021-10.zip | 2976 | 6fbc1ced80b2d5b722114394ce145bfe4fbc40ad233b2ec0316d3bd45b8abcaa | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2021-11.zip | 2880 | 8c3170955683fc914da107d67d8ebde0cda6f3a6250e9b4b5f6ceb94f5593712 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2021-12.zip | 2976 | a216bab60744f399e55561df822644029178827b352d1878fd6116082f70273d | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2022-01.zip | 2976 | 46e0bc4607df992e4de6a6e76e2bf60b3a19db2b11f7b07d4a4bac4e26c6c35d | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2022-02.zip | 2688 | 7b615ec48c6bc9f4a723e08d9990136554406640055c2fd084e0c0b63d405d74 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2022-03.zip | 2976 | 2ddcc24fbcf2661020a218f2251b1cb3af03bf32633efed028c0d0921468cafe | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2022-04.zip | 2880 | 911e220f50a2a1798d35b31fce321cc4e61932a0a370c9e6837c27ff4dd8f0a8 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2022-05.zip | 2976 | 31a46b1ac257f1690e6b16c606b2fde22aebf2d605047943d885bf28fe813389 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2022-06.zip | 2880 | 7115895dc1e8425ee5ecedb18258e293decfc7769213362d928c42a29d8b6127 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2022-07.zip | 2976 | 6cd98667f9b7a127a413bd061103800f2707921a9a231e18f47d71816ef86ac8 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2022-08.zip | 2976 | 517e241a31c2062c50ca9861eb832fa9b3505b0ae67350135d5a74d812228eab | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2022-09.zip | 2880 | 776bd8021ee4b7dd8dd6530bd8b0d4f4a3287df2a72810f5dcb26e35714c8903 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2022-10.zip | 2976 | bff25dbfad92e9c551ab77b6411e29462dbde298636144041a775330a126cd1b | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2022-11.zip | 2880 | 7f74daa2a5f1631e5b60d0dd035dfb60c0d8e5f0105820484fde8b8914d07986 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2022-12.zip | 2976 | acf8b92a5cea478f7c32ab863b977836f629d4ff3373d20bb2b15673b57b87ae | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2023-01.zip | 2976 | 7d9c643f940a65eaae7f8618a5f997ada493076a5f91b02bdd77b559d2ab2514 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2023-02.zip | 2688 | 3d2bf498800e0526d9e7503d8f20f7dbd4fd1908e90570053a7ec5803b31118e | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2023-03.zip | 2976 | 843bdaf3f134e74e6f0efecf46dbd92952c61b9d57c6ce8b556392d81526ec48 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2023-04.zip | 2880 | 4a9416010259d5219c25ba8d29eac0928ecf6876fc4d6cc751228110e97f5138 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2023-05.zip | 2976 | f584af353ef1a3bef7f45aa17d8826c622d04a2a817fe0c6289e37b933959b54 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2023-06.zip | 2880 | 8fb734f8a60a161b2f17b5458ed3659017a61d2a5dd24d2d810243ce1f621032 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2023-07.zip | 2976 | c8df4ff96d804f2f57e51049bf94c11bf8bfa2f9333c0af29ab8f2504471966d | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2023-08.zip | 2976 | 8ba91ecc5bf5573c3840a2f22f4b0b6d307fc659a9e11df3c3a6e7bcf332150f | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2023-09.zip | 2880 | f1f628bb4b1976ba632150bf999fde302ddcfc8899ff369a5119bdd5dba1e0d5 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2023-10.zip | 2976 | bf3f1b7d22b67155373cbc0334ec44c34c8861bf2127ccd432698d95aa31ead6 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2023-11.zip | 2880 | e70b84bec57cc0a76f9066cf5277b8c2ea3f4f4f03771f478a350160fa81b564 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2023-12.zip | 2976 | f6b191e620d269d229dee0c5b9abfb6e9610bd0a8e6718d2a96e0e820a013bb0 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2024-01.zip | 2976 | 76953983fcd4cc35ac181c4a1c69d28cbb4ef8b983021aac84a111ea4e82ef69 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2024-02.zip | 2784 | f6a9399826f593aa23746d920e595e9705addd1154d4ec53fcf7a2564755e67b | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2024-03.zip | 2976 | 0f7dbdf7859f36d41c1444065409b2c9c4d66f5b3008647436fbc1b7a0d9f080 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2024-04.zip | 2880 | e1e52aa89d7004e4b93af4cfa5d8f03826881604bf2a990fd2f6979ed754c7ff | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2024-05.zip | 2976 | 180775c3969d5e1a4f80dab6d62639945db50ed26b7fb240e66cc384d572295b | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2024-06.zip | 2880 | ff353ea993bd5db2ac704c7ab30b0f706216208da92089875daed06177b7a805 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2024-07.zip | 2976 | 13cdc84f34becfaaaa9736896a0a0c92fa64bb20e84492569a1c1bb401634095 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2024-08.zip | 2976 | 7db2001bc9958a0f42748ab56319a067be0610eb3f69ae7360251f9c54b933e1 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2024-09.zip | 2880 | ccc54f637eb90c3dd2bb190b3bfa40340c3812917726d203b5a9c94b8d27c727 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2024-10.zip | 2976 | 64c3283e3e1020fb99916e908ec129c7ed2829319889db87319f3b48c72f6217 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2024-11.zip | 2880 | e54cdf3523373e2011ca133f12ee18ed54cf0e5a1a59426a9746fd2c39313a54 | verified |
| monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2024-12.zip | 2976 | 717d3e617fdc6f5c486c16d2f2c0e3e0929fd9158f75827bc603c003ad709544 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2020-01.zip | 2975 | ae477d3d9a3259ef7f4be198038bd13def265fa548ff17c222c9dc61b9114368 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2020-02.zip | 2784 | 166208d28a3ce654d74baf8bdb6982c47b5b7bd9b8afcc50a9279b4735a72842 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2020-03.zip | 2976 | 4cf0c52b93957f682ad2ee74dc46717eb84c4083b96af5c20a129d704e68f6f7 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2020-04.zip | 2880 | a42c16d75369807af013d94da6095b2346b865d8780b441e8d15144c3341f039 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2020-05.zip | 2976 | 1148b492d6af7dbe242942055694a3fba8017a89e3bc39b4cefe146fd8f28cf1 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2020-06.zip | 2880 | b2311ef141dae561b81838fefcc36d7f7a63bd4f858f56deb4250cbbd20c0828 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2020-07.zip | 2976 | 89e363023c36433417803d5f814552145f8b284aaf5fadc19716a5575e6200a2 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2020-08.zip | 2976 | 456b8e29b27003996e7f8e3a950bc34f4ea4848595609a4f3bfb00c5c5195dce | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2020-09.zip | 2880 | 1575df7681f3da0007827487a5c4f4a55f4a3cda8bb7640da46e33f1fb044ac6 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2020-10.zip | 2976 | d7c55a131901ff707aebe85efed075ff9b868aec793de1d131656f9991dad892 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2020-11.zip | 2880 | 7c33dfc25ce9e80253bfa40698e1a64d17c09e91149ab95cfbaba57bc8ed06cb | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2020-12.zip | 2976 | 0e3a59e3d4d79573434184e10ac86eda55cd958f90eefdb00443fda020683614 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2021-01.zip | 2976 | 97f228e0bb783b6e06dc00cee5470f37356b24d52bb90061577e931e9c6521ce | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2021-02.zip | 2688 | 265c3c795aed9677d36b16506620b8e1c68ddcf46b28c76a25e47df7e5ebf60e | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2021-03.zip | 2976 | b0befa74387d14ab7815b363b0200777c6a62c2619f356d26b1ed22d9262e21f | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2021-04.zip | 2880 | 3a49d3b7b00e1d7fe0fdb2ee470a9f1b572eb20f0d714486df45e1860bf1b55e | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2021-05.zip | 2976 | 73eb001945de9ed0a089e2aa0f2889c38ebcae716b96e11bd6794388fecb6fa4 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2021-06.zip | 2880 | b1a5b5d5fb91c36e42bcb28d6d84fe91e886cd56b0a8c812f913de3005ce8f75 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2021-07.zip | 2496 | 0fff16c59a91d579af0bdb9295e57c7aa7196fd17d4d149d77b1b3207d43d8cb | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2021-08.zip | 2976 | 231b83497c347116290d367c4570b7f54861b9fac5e94fda9d47574e4b40406c | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2021-09.zip | 2880 | e7e68be1c845d9a7b9fed994b8b7120807d87f370b189d7baab45e1265434b46 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2021-10.zip | 2976 | 0223a32f4f1943a7bb5b00f15c8c0f3556ba3e28256a880b1c0861bd8b01b214 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2021-11.zip | 2880 | c42a58dbc1a43d5ec340bd7b1e0701be208ad7432ac77e581fa48c4c768051ac | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2021-12.zip | 2976 | 8aa10d3e6304034141137c2bc5d1beabb5e47b1ab8dcadf54bfccfc9ec7b363b | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2022-01.zip | 2976 | 0350f9fa5e33701bf0def8eb254bb041c8e61b5c1df90c2b285812cd13eda602 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2022-02.zip | 2688 | d22530553220679a2e52a4ce2a35a13399a98adef08db9bb4fc20916a3f2ae4b | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2022-03.zip | 2976 | d1a2a1bc268d2a7d4f3e20bc08d7efa8985c639d82e9cc8ac033f433dbebe5d1 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2022-04.zip | 2880 | d065b9c799edc8b04c50c6618abea27532d2784a1cc4d96126577c506aa862ee | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2022-05.zip | 2976 | 5b4d09ee30b1002e6573de6dba5b43c2882c8568cd242da85707fcc444d21ac9 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2022-06.zip | 2880 | 98dede19969b73963e0bdaed0cf29ded9b086c614cd086be88d7ac8767aef543 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2022-07.zip | 2880 | 74f17381ea278153afd675b8409bbd70f496e9f7c24b8c89690ff1754184a2eb | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2022-08.zip | 2976 | abddac4d42620870ea9d09565ba494e3ab2a7eaba3351b0e894338aa677b8cbb | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2022-09.zip | 2880 | 5966f922c4b23494dcc004dd4c7c58a94b7ba090ab5c99d835830aae552c81ec | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2022-10.zip | 2880 | 1e118bcd1aabba4374beff493dc20da1662599e9517d6efbc670f42a82748e5d | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2022-11.zip | 2880 | 1e0739bb5693750c4008925435872118d8d6afafac3be4ba6e0e1226c2c90aad | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2022-12.zip | 2976 | 590addd6f3a896d3eef9ee3f75492699c025fafed0f88e1212c19eef6c7b7e52 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2023-01.zip | 2976 | fdb3ed021855551bb5047072965319f1e40e10eed6c466e487f5eb888c888b9e | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2023-02.zip | 2592 | fe22c79e61fa72b17e64d58209d6cc890ae752c7b8ae8d8b5594379f3f516fe7 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2023-03.zip | 2976 | 40336862e8e8a5097c5a4113adb81ebffefb31a489c4c4966ce6aa9f9b210601 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2023-04.zip | 2880 | 514bd65df49b55ec1e038d2a792d063bccbb1f8eb154cddc0fe8300f5bb26772 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2023-05.zip | 2976 | e0156dce8b6a42eac03a0e46709fcdec9a5537b997b68ee5579b32b0488c3d75 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2023-06.zip | 2880 | 06f22871cf4b82f364aadb84d5ca50671fcd853efc3af037d4168750afea1777 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2023-07.zip | 2976 | dd2aec59c5e48cfdf316296dfb1aaf9de45dc5064e714cac4e082b2d47add62d | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2023-08.zip | 2976 | d2a56ce8417f92bc903953d8c8f4635b211ed47ca904932603819e571b99cc9c | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2023-09.zip | 2880 | a600291b3109e0eeb783947dbffd550354b24dd3f9fac2612f1d76ef215d50e0 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2023-10.zip | 2976 | 25e235ee566fda3cc24261aea3667ff33376c21774b3428fe34a4d7274a7bc59 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2023-11.zip | 2879 | b6b090c627a53849db3ba6657e0ad767cd15e1fdef5f15465b273d0c2584f74f | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2023-12.zip | 2976 | f1c827e6dd177777eda8a1db09829d84732f708223a18890766f2b47740a88f8 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2024-01.zip | 2976 | aa64b8b765a37c28f11235f2f2ff59f8558b9ff62251315de8b789a22698c926 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2024-02.zip | 2784 | ce4966e1db0c8f9336cdb2420941d4586ec8b0d6f51878b3d94e231fd86ff1e0 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2024-03.zip | 2976 | 0997a2ca7eb4651c01e3e1c5f31e2a469587da9633d41295fa60338cbd8a8791 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2024-04.zip | 2880 | d4d2205a569ceae45cd38462f3ac479d8f5e6380b9657f1db8e20dae9a7e9c76 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2024-05.zip | 2976 | d71f9a11587b79d3a31ea4b2ea1fa57c157506336c70b14e5e6cec0aff4413a1 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2024-06.zip | 2880 | 0a65196979a76e7f4661b25fdff365f490870216ecc7b44bd34cf7e6e4a78cec | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2024-07.zip | 2976 | b288ce4ae420cbe03c8f41737a84872c8a0640bec87a03c325984ce95fa7ad6b | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2024-08.zip | 2976 | 3c4664c4b75e98a85ec8b619062e94a71dcec77a4062f120a9988d1ae1ee9ed2 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2024-09.zip | 2880 | eca5dcacc7bf7ac6118c72bc19c2826893463ff5bcef6b0246fe20230da658c7 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2024-10.zip | 2976 | 41150843f1eb21da5ec8cab9ac788118d0349b8558ec267bf3f954328b659f34 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2024-11.zip | 2880 | 625ed7ceb449a248ff68265558152349090e42178611642faabca5ebd5537a30 | verified |
| monthly/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2024-12.zip | 2976 | d17f87eb0fbbd3c8928cb295515b8d65982a813affd7e1574268ad97ee14085e | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2020-01.zip | 93 | 7f81b2f3694d13779e7e896b69d60cd61e9444d7b9f9e90df761935e1c1b76e2 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2020-02.zip | 87 | 6599466d108d120c64a078824326c063ed2d4335b3292e52c5e572f79166533a | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2020-03.zip | 93 | eee845fde6336e29d25889563cba3d2cff2d4d640e51fb1f82ae9b28cedaee77 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2020-04.zip | 90 | d009ce034d08c3dcf3e7f874b0f8b0ec76ba507bc6bb4e007e541df537bafbce | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2020-05.zip | 93 | 3f2b56dd6b9a42457009bb367d0adadd3cf7e2216cd325172d0089e3883125a8 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2020-06.zip | 90 | 30b3470ff98576578973d75e3c157a5cbf1778b11e4c26b4b4ff70a3cbb348ec | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2020-07.zip | 93 | 18dae7b11075fc0fba79ad47df46683415cba5d027caa69c66bc2a5c9d9b459a | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2020-08.zip | 93 | e6f6d1749f674c85d4766e0eb36af6ea40d91a0674234d30df80eb9876b094e3 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2020-09.zip | 90 | 7ae9a3b6afb2dc06e46080582908ec8c27063b707a14c7f1e679dc991ff48032 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2020-10.zip | 93 | 4c55b191c101f39c7fb193a6529665dd9e83302ca21876521e4c93b3902e9fb1 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2020-11.zip | 90 | 676356a2d075caa51b4f8ada026e9430dc320ffd23d2343b13b7aa25324ed6d1 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2020-12.zip | 93 | d7390f90edf54cc4ad9bbe78e2f6b291ae06ad9539f591a2d0fce445873bbd63 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2021-01.zip | 93 | cff916dc4b638ec3de97828e8911cd91cf7d7a3d0836ec0175869c374e66823d | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2021-02.zip | 84 | 819a7b107443686adb313fc5fc223302a29f3981e1d1bd9828ad0ade65a8a8af | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2021-03.zip | 93 | 2125fd300848938c7b992b8f7b7b5007d5b277a4ff1ebda7da083b40242729da | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2021-04.zip | 90 | 9cd888e3b0a1954813d0062c2e60426fdc8e34a7f258f6838371ec67f535b028 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2021-05.zip | 93 | ed934afb9cf84df6ecae742e755147333a84244836a66b51523abc66dd5f63af | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2021-06.zip | 90 | 7b8d9bfb8816636b800764dafb2aa2307d19166c695bfa245adbf7d01d61f766 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2021-07.zip | 93 | 8ab3df641d3bcf40527491f8e26d046ad2b662d1950ead9555ad32975571b7fe | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2021-08.zip | 93 | 7eb681cc45b94176f4b9192a62c3a1925d79031ba001cea2d8dec6ff6e5b9c35 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2021-09.zip | 90 | 03f25a7c25eef18d5f5b5b7bb0b664cab7a210b409f37e95a54e141808a0752d | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2021-10.zip | 93 | f25820d6add687addbca3ef43bee58f70853a6da53832a0c1bc22d00dc8ec64a | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2021-11.zip | 90 | e2e6b2d7218607e7e4a38137d50f553c2cfb901275c19edf567024c1cc6de85f | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2021-12.zip | 93 | bf3ce484faf41d7dccfd38c5cc3d8de34d8297df30ab10784e874cc10fd1b310 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2022-01.zip | 93 | 22ee19079b620f5c6d820e7d7f8bafa7fde866d89bd664863b8bd527749c12cb | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2022-02.zip | 84 | fa95088258a905c79ab79e8984d2f6f66933ec2e814dbab4ef9da89b01ab484a | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2022-03.zip | 93 | 4cf0883bc07f4ed4cdd3b0d8c0d166b4d15d21e666ab752f9f44401af4d6172f | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2022-04.zip | 90 | 57e2776cc68b3169fc9f8632dad67278f470cd453407a8ebe6c87963c8a31357 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2022-05.zip | 93 | bced8a5013d09742b96682e6fd01ad4456213515a03d7586ec2b1f2689af5255 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2022-06.zip | 90 | 0cd0708f8903829eb46f98cf60f4b2516c986e1ccddf6620a5912b48e16baf93 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2022-07.zip | 93 | 29d58cce0cd45f74c6a112039835c6d9ee5a7e60e7c38c2503beb7930453a4fe | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2022-08.zip | 93 | 6f4f0c6c84c05694b4b4a5c085776730fd4059723eecd98ee6ffeb3fde4da811 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2022-09.zip | 90 | d62cd4e13009de37add446dc4f63ead4c56dcc4955a1e60f6726bcadc5a68fa9 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2022-10.zip | 93 | ad9efed10d4ca1567b865d7a158790977cec1b925395634217069df6696c8bc9 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2022-11.zip | 90 | 8febe5bec1a029e993bbf27490761f8c47c32849bf7dd13441b2b2f6ec1ffb51 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2022-12.zip | 93 | 4218c78331bcc4dbeb5768fa112242a880971c1f2cfd1d3f32aaa26ca34069af | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2023-01.zip | 93 | 05e3df32f28d0d50f4c5a280adee9368b4a66fc68c6ddca1b3277087ac0d19f5 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2023-02.zip | 84 | 5227accd9aaa59f71f5e682abffb58be5f99573ed208ab968b1704c81ac11345 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2023-03.zip | 93 | ab022adff9b853d2f33cf80154e77c770f57c3392f0bbc36564b2e2cdbd0e872 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2023-04.zip | 90 | 2931039d26818edc65d4faefba84945fd1ba52989dd58fb127dc3cd7a12c7fbf | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2023-05.zip | 93 | 5d026fece46df86293054c8c56c2c8de575d30161b82979b11831831217a246e | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2023-06.zip | 90 | 3ffdde6f1dc9c3c065d77ae43f3ba64d19d4cb76512d4bc1d541933d4fb2e6f7 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2023-07.zip | 93 | 0304baed9fd407293a8a8040b30a1b68bd344803b630d33530375b421733a930 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2023-08.zip | 93 | 516a8f50631c6ede6a9642f6d1590b6a22c33ba09935501d2ace8dc1396501fd | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2023-09.zip | 90 | 3fd9df6fd1eef33cf5fe625c27012359bc6d64a68c109305d7b44a0354f533c2 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2023-10.zip | 93 | 03105cc140150bffca834bcccbddc6cfee245e079d2df1759653243bd6e92448 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2023-11.zip | 90 | 8015d2997f8d5e757ff3707ee87800ca30a74da0129daa747b64117f07bcc186 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2023-12.zip | 93 | 8f02fdd2a2da261bbf13ab301c74bdb57fae005f19d5088e9ece5f8824c1a2a7 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2024-01.zip | 93 | 3e0d30870672aa8f0f937881056e3cfd55913ae5c780cd50b33f2763aa0ba58e | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2024-02.zip | 87 | daf1e4901e3d6436d82ad60f90d007eb5300be8047cfef121007203a7212cde6 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2024-03.zip | 93 | 711dcaf2a341aedfd06447b4117b540f60adb0784c5e64a313c718e4cf092bc3 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2024-04.zip | 90 | 6d220b8e2815362a11d294d35dbca28568370d8295351937eceec10f2b359b85 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2024-05.zip | 93 | aef8c5fdce1493fd570b5829a72f2f17c7e459483390f25544d16c2a30be592e | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2024-06.zip | 90 | 43fc4473820d1fb4fe340d1b1951a87555f6841aa352e684fa95d6adffce04c6 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2024-07.zip | 93 | acab0593c1452660ce74a6c239fb215c1192b0a9c6e8c1689e6495de40a0174b | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2024-08.zip | 93 | 7003d29a43dd5f9357f838da8766834954939e22c1d80af682d9f33984f67b71 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2024-09.zip | 90 | 6ef23b02392b481ef9c3855434bf3644289fb6e228b4f7d9a0dfc6d3cdff1116 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2024-10.zip | 93 | 26db65ac8020d80ece35df79c254c5f7e24427529bcceeb2972748c4fe2d2707 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2024-11.zip | 90 | e1b19cccfe2cdcba48b022790789b7b01edd86c075f39bc152e44c267d43bd51 | verified |
| monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2024-12.zip | 93 | 069409f525ebf6370ee1c7defe475167de4b97284c5ac8e68768652968cd3dc9 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2020-01.zip | 2976 | be850bcde4421807ca925375f9f529a94e132be473382202f57ea49ff124c8d6 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2020-02.zip | 2784 | 1ee452ca7e0874b3170e7e170c39516da1b4cbbc7760a715733fd47fcc79187c | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2020-03.zip | 2976 | 5c16b4231cc0366d246b60c4daafc3c7fc7127aed43a7401b7b4743d1898f505 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2020-04.zip | 2880 | 4fd06af73bdabdf6eb668dc738550a337cb8647a0c7c60b586abb39a9e3ba6ac | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2020-05.zip | 2976 | 7095867a2ea3a9123469ec2bb13ea4865b7b092f6f2edf6c67c8a406852c1607 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2020-06.zip | 2880 | 6e91d9437b28a7f6e47b43ccace4377456ca6cf75164affbbf1b5f33687f630b | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2020-07.zip | 2976 | 323cdc8f50a1822c421d15f715d9d514d513c2c4ec479d4f656228b2e0f3944e | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2020-08.zip | 2976 | 817d409f95802453bb62d34cb3a76475d863695429b3f62304a47dc858dacb98 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2020-09.zip | 2880 | 44cb7ac27035e1abbfb0877d7a32e707c8bc9b1e8c5c31e4efed45007db8715a | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2020-10.zip | 2976 | 9c65599b32eb9439f6ee80dcc052c111c9d1eea2fc64f858a2b78d47a516b62c | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2020-11.zip | 2880 | 3d5347a1174a5f641220d589877a1104241eadac7ee4a459a6b6b269329961ec | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2020-12.zip | 2976 | 5790ffe90d9808ed526b274f78f3534f7516f38d2dab69184a4d26f0846dab4a | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2021-01.zip | 2976 | 8949195778e2b05370e9082dc60c8f7a9c83631252eb9491c3c3c84b07c0bec7 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2021-02.zip | 2688 | 779cc2fbd39b028049c038233b9d3c1fcfa41ea9d1c9883f33dbf7ccc3dbc847 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2021-03.zip | 2976 | 26b21140c3dc70d0df78db60ca98ab1be8d5a874eefc74c72b037f720167d0c4 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2021-04.zip | 2880 | 60b7d0bfbed9bf1bbf9554dcf08f9c676740ef7161fddcc0fa408846a8072878 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2021-05.zip | 2976 | 77c8ca3914321c8e59c34ba7d23a3c7d63f5e83c219e55c767ce9953022dcbf2 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2021-06.zip | 2880 | 913546ade2f9425e89989e839ca3d3d14ac29838eb83e2fc735ea2438e2eb141 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2021-07.zip | 2976 | c5c52ba14f8964e3669c7c147358981b2d31e0b7982b0567f1ffc24ec857831d | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2021-08.zip | 2976 | 95981cb8a9dda8d51be3a0d323d8d89ee4410f6e4ee3ea74e41d54b8152770b0 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2021-09.zip | 2880 | 7e9db70488fe7324c7c58a905638bf81437f11c61018238190ca6723a828e9e9 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2021-10.zip | 2976 | 755a29a1a30d7c18f6932a5ceb16288a61968fb2e1ada5611b58c5aad46947da | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2021-11.zip | 2880 | 016ce492025483e69485963f4d503ef0b04b7d961f2c89f2fd455d6bb15169fc | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2021-12.zip | 2976 | 88eda6c9262c4322022ed9017232756e9ba0aca6a3d4d34c23850da6f241812d | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2022-01.zip | 2976 | f34e867abd33f17c4c9722338d1e6098da86ceb1ed7e68da704de4a1a6fc0b62 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2022-02.zip | 2688 | c4e6259d3d5bab4e1d2349c42d6ac0af6514237b55683a36364672b9be5ec77e | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2022-03.zip | 2976 | 763c04742dd6d47f2c01b3215bededcf606c07e7df0af78c341fe9590c5d7d65 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2022-04.zip | 2880 | cbab8ad431d7c56272aee8eb21be74c33933e63aebeb45fdc0a51d71e3342a29 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2022-05.zip | 2976 | 89f651e2e396166ab54a66e53fab3061eb82f7c1bdd33352752c9956da586aae | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2022-06.zip | 2880 | 14a2d341f726acda252f3cd17b20a21bc75b8566fe5a4d060afbc3c763922dd6 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2022-07.zip | 2976 | c248a49cae33740d26b9ba7f3828630fdf0428ad36c68c8752c276e11f4146d0 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2022-08.zip | 2976 | 6a9e64b652806493ec753eec55780cad6420e8fd0daf007778641368d1d4ccc9 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2022-09.zip | 2880 | e3c24622eff11720bd241a37a09eee904424d5f095bed163803faaec1f8094b5 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2022-10.zip | 2976 | 8406a50b9db5e1b2c2753e8496372f9199193041c698aea959faf40e7786fcba | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2022-11.zip | 2880 | 353bbe11f3aa0dbcd0772c78232e2ec104b02d105ea4173e1f619eed943b5971 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2022-12.zip | 2976 | d311ac52d3a542b126e1b6574498609c32c5f0adf566d9f6a5b69c0b72f5a059 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2023-01.zip | 2976 | 4b94b8078f553d56986966a816ab1888b57f1c4ac4be9385aa8eb4a0f5d0b5bf | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2023-02.zip | 2688 | 181f161c13de3e1918f987845d0d7a3e698634d98e5ca83d2a46baaa8602feba | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2023-03.zip | 2976 | 1402dfca8c6b948335ab7500cae23093e734a112c11474fab8f10bc93bdc07e9 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2023-04.zip | 2880 | 55fc2dcc0749ab4b21d12aa9f8d08148a148dc520fc0cf430409189ade9d26c1 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2023-05.zip | 2976 | 3b28964792ad73c04a2c95a40704b426b1ebb2d90e215531406d7b029f6b5c3c | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2023-06.zip | 2880 | 14cf1b27bb9325e34df4dd0cb2d2b05ae63a6d5706dbf5e0cb6b8f7e92e4cbe9 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2023-07.zip | 2976 | 7a9c96acb0a88270fd79f7ac5b154ba34467d33c600bec63438bbefaf13e1660 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2023-08.zip | 2976 | b8e1882d9bf4ca6755794b20e8631fe2f030a05e252d0c94d14d4f0638aa33bf | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2023-09.zip | 2880 | a4f6804bd2edb66ff385d70a029a52447e68f31d94cccc803aafe34bb537d8ce | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2023-10.zip | 2976 | ecd769121c93962daf9cd5ebfc251e44466db72cf9e1487ce343888056dfadd4 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2023-11.zip | 2880 | cd0ddd41ffd597a7c886cc84406c7e12d8de1d1a330680e9f47fe50f474f46ec | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2023-12.zip | 2976 | 8df8f98f81eda3ffc0a3514d9b643c0701c433fb2ee2241dac4e04abe6d312c1 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2024-01.zip | 2976 | 297428b35c676c697975fb7e9e9d3ca4c00f89ac7796df5560854822764b0d1c | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2024-02.zip | 2784 | ace924d4afcd55ee43df9ed33423196099ffa83df6043c1310a110df0b3752d5 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2024-03.zip | 2976 | 9f3b2fc59cc0e30fe2baf0d27dd1f561672f1daf9575b0e7b24fab22e0231734 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2024-04.zip | 2880 | e9c10a021e622dd6728b6114dab2c3549e3d52d7d75ca9aea4530cf8e1313413 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2024-05.zip | 2976 | b29d1019e7c8e01eaf9ef096b7e85932918ec652e7b67afeee86e877de6453e6 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2024-06.zip | 2880 | 8185a2fec997ba390b15af9c10bfcd1373c9e2cea18eec0e1a24f2380e99de36 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2024-07.zip | 2976 | c2fded10ec36eddc4e87df6850c87d7e0d2d8b21992eb6ab693ee7913e3dd426 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2024-08.zip | 2976 | 9dbda411a4624f5546de5f42c7f49fdc50e91878d59fcd1f0cf331cb42f8a3d8 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2024-09.zip | 2880 | 57e07af5a0862da969e4b69e8ea0f9d303a7fb691e3b75280ed4e919aa09001a | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2024-10.zip | 2976 | 43e59e7052b1851de4718a041695d437b7d1839382db260002c5c184823dbf95 | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2024-11.zip | 2880 | f44d3cbcc68e41841d473bcd04394b3479fa0ebbe7390395294f1fd177f1420c | verified |
| monthly/klines/ETHUSDT/15m/ETHUSDT-15m-2024-12.zip | 2976 | 9a6a745d78d3820463c93eb39e8d566f399cd6632facc5331333d8820c1ee16c | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2020-01.zip | 2975 | 973749bfe6e4154fbfceea8580af5c97f528b548ae72f08f37740a789b43abdc | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2020-02.zip | 2784 | 3eb2380123e908c6faed02915d554aa462ea93fcabe34487967cd166fef4ed5c | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2020-03.zip | 2976 | 2eca68d9de71c7211ce693fb0518f50edebd867cd50c3a5e8b8decb696f4aff2 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2020-04.zip | 2880 | de51d097af40ed164babf630412ead67e26a664ed9feb768b08415ba33052866 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2020-05.zip | 2976 | caca3a4df79b27c7764908ea5d777763c4f12d2f71eaa85b07e9b390c9678c9a | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2020-06.zip | 2880 | f6fd4d6ed4746369af2ca95eeb16c46d4580c64798f9d1276f60b01a2a1c88e5 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2020-07.zip | 2976 | 54afe4e5d7c824b43a82e5b7655dff15a2dc4e01d5257c273491c48de11f87a6 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2020-08.zip | 2976 | 308f163537048f9b7fb7a8efa09a8ef01c09e9e854fea878ee8b04073bca26b8 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2020-09.zip | 2880 | 79d61a0988649ec0eca0e7c17eea83c93b4e4ce659ac8e06a25d6ee24e446b94 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2020-10.zip | 2976 | 97b4a965cc3e35a068dbcde17e1ac9aa996bf37dd72d48e3f318c27f8c95c879 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2020-11.zip | 2880 | 07ffbad0dcab21a652e85cada0d01b27af59ea698d6bc8132679762acfd674df | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2020-12.zip | 2976 | 7ab4f73171defa6488e7de67413d0e045027d3c03e7cf95ea2789ec168339369 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2021-01.zip | 2976 | 148d08b33404e1ed0f8480884f74beadbb5ef961b39fd233d28e06189bb80031 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2021-02.zip | 2688 | d571bfb5a165a44769ff98af922e74ec2e84f3846d76503e2d75b523cdffd39e | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2021-03.zip | 2976 | c3a48417f7b47a3272c3526c7e99a27a7695ea58d8663f1ed972c323edfa8993 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2021-04.zip | 2880 | a3b8a82296defe753d68e385c1aa5f5e6c19adea485f6481b98adb8e57429a39 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2021-05.zip | 2976 | 3d93614773caf6ecf6590081b371074706dc608b6bb7f1b4c06203dcbd0fd99f | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2021-06.zip | 2880 | 7f354813c0504e6c8747ad77a02be9fe3093faa293b7cd1dc6d9977211009529 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2021-07.zip | 2976 | cbd1371f86cd854d21cf6ae3dfeaff2f0c19a7ebb6bd26548fa7f246a06fd7af | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2021-08.zip | 2976 | 2960da28e985a4626248b75636c50c0ae32cb08d6a014801d6b18826c6e9aaf7 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2021-09.zip | 2880 | 66e2b5b2a897c5c2549fc8c40cb6840fb7c294b5053f994b454d3459096aafaa | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2021-10.zip | 2976 | e5ee5378cd29a3382fd0185b773ca02ccc8e08eb79842548651d4170c0766db7 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2021-11.zip | 2880 | b07f44992826b5f12a8fe58d3db139fab060f3174672cf950d08e664c8ce4395 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2021-12.zip | 2976 | 5dd2c75b8710c1f5376f3bceae3a746949078f35d215ab22c68a5c339119a8a4 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2022-01.zip | 2976 | 5a84ec85e452106f20be0e683f6897d19157c792899248ecab180bc226ce221a | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2022-02.zip | 2688 | 7d93158a3b3f84809f96d4a7ee515e2cc78a2999c6b3f0006e0e5e980de96f3a | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2022-03.zip | 2976 | 798bbc9e7c7417ca6c0b405b24b19606cef7de94ddcf1658f33d5eb151eab821 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2022-04.zip | 2880 | cb18d501cc74db55fa5f44b06d7c9cace9fe067d7646a7340bf4b09d96a09704 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2022-05.zip | 2976 | 0827eb9f9290d1da0f7979af251d29f57fef6b6f7829bacc3fb77b0de7c98825 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2022-06.zip | 2880 | 6c8f3b8491a082e47849d54b7951aa32b70eebcbbbc43500eb038ae72ea2aa58 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2022-07.zip | 2976 | c8b13295c978120840231aabec0089fc8e127845232222611a48d65fab2a575b | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2022-08.zip | 2976 | 01192574b8a110b9f92b8ff455aed6955f85f05a57cabfbb5902d979056e41e6 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2022-09.zip | 2880 | 894d405aa5893aefb571638103216e689efb3554dc15de3cfc57f700650fce0a | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2022-10.zip | 2880 | f3825895cfb98ea05a2c03d4c2ec0237a64bf4dde55f871dba0106b078e480e8 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2022-11.zip | 2880 | 4b4e20ce9d81beea8e76da626951d93abf081a0782cf37c2ad02a53d1a4ae856 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2022-12.zip | 2976 | f93888f23346b09883826e7a9d38fa84c9efb0d97e9be493909f974efd706651 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2023-01.zip | 2976 | 0974619d42073a6b1a72cb74f055132e07927f8702a3586ed8e0d767e427fe00 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2023-02.zip | 2592 | e9e70c79491a3d39e9edea3fb66203290b0ce28e81c4d46adb8e5e14e8e94344 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2023-03.zip | 2976 | 41df508614d71c57c118a12730a3d6460c7ed719c59c18c10828535d039e82ad | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2023-04.zip | 2880 | baf2585fd095431b66dd76136f076b6211ddca4dbe8ec26ffc8a7b5e6a61ee53 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2023-05.zip | 2976 | 0d28092a6daaa00faa14d7b8ceff28defb990599c748b792c742a911be5f2079 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2023-06.zip | 2880 | 05fff86356cc984c2db1606409088e8d80038d03fcc82508d4d1d01fd798263e | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2023-07.zip | 2976 | 4a911c68f70a41c783bf8973b1fdb3ae458d3d437da63a5e5928c2dd06e4e690 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2023-08.zip | 2976 | 96743ff0dd53ac6cefbead2937bc08d41bc4b0ce0b05d4bb1823d4aaa1bd4e8c | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2023-09.zip | 2880 | 5a52d9ffa24e78eb962edd54b0ed2e41b0418ac4c64a9d3770f791b25c815efd | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2023-10.zip | 2976 | 975477f1ca4325bdd481dc7520bf568323fadf9d930028ac2cc63b43137c6630 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2023-11.zip | 2879 | 47b33624fce1af21f61634dbd94cb41205af1b3462ec2f42088fbd5993509004 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2023-12.zip | 2976 | 3d90278357edb4a23f172633fe17d55aa221ba8c5652064e997d99b1f07e1a85 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2024-01.zip | 2976 | f8dd39a8001da0bada58ba2462c5b65d94f160ed26d59880179b50a6bec34dd3 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2024-02.zip | 2784 | 2391b7aed887c41c2a7dce42fc63afa9d0343d5286fbfcdef53888172662854d | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2024-03.zip | 2976 | 6d32cdbb7c9dda66aab69c8b6b414c0d1cf0a1f4d3f617ad9827f90500aeff55 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2024-04.zip | 2880 | 394515a340e70f500a04fa1817bda11efcc605da1ae38796e9f6cf69dad30c14 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2024-05.zip | 2976 | 2ca68dae3675665b72c84f7615961095e1d534955fb81072fb59370005c1b80a | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2024-06.zip | 2880 | dd7e3644f1b63cecf9ebc6f6cc5076296ae9dfd2c10c47653feaaba7225dc33b | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2024-07.zip | 2976 | fe7cfd6031b0b6887f6845c06d5f6f001cd5a14d3e34591648485900ccaeae71 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2024-08.zip | 2976 | bd05db60176d23bed16463558891a4fac1e4449c97f94624213f3f13dcf5452e | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2024-09.zip | 2880 | 09d1bef18c7462532d3d561c2c366545d5137732030f7b33628026d9464505f6 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2024-10.zip | 2976 | 2a2c65bf6194433029939a38938d8eaf18d3103a499e8b419aa23151200d3518 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2024-11.zip | 2880 | e8e22ec578d6c3bfbf08508beb2016d0baef48f8544e926c3edbd79c17a6ad82 | verified |
| monthly/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2024-12.zip | 2976 | fff29ad0e11e71eccd9746a70c703960c36e5f2b9eae2178ae9b4238de401b23 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2020-01.zip | 93 | 0ce8da3b2ee7eceb6616efa215a2a1b1aab7b5b04becebe73634a95ec0abfa90 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2020-02.zip | 87 | 5a1de843dc3f098e86ca3c0979b38591d57d18664a1079588e61def93224fa06 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2020-03.zip | 93 | 0b9edb31ec6aedad0248d54e89b7ea5ff3cc4ab719519751db3de334caf54303 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2020-04.zip | 90 | ce2208113358208182eaae41971fb5762e1794a04b4a606368416d08eea2d41b | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2020-05.zip | 93 | 77f5790ae26f95caee52b58317ee65d13b0eeb61f73d83482fd5d3aa153ab300 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2020-06.zip | 90 | 2e6af078edbe3e0df30d12d0d381652949572ce514222a257efe1f4eb145dae0 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2020-07.zip | 93 | 1983ad90e1d1f98eefd2c23b9eb209d26e4e2efba2f4e8b5e662e8a7d563bc56 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2020-08.zip | 93 | d4e766270a078741387ba564103d285ad9a2c05c7e6df9ad0b03619248bb041f | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2020-09.zip | 90 | cdee5c299c22dda85a5d5449e19250f7bc66c0d52759f9de0a49cc233520510d | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2020-10.zip | 93 | 47749a38b41b185d786af96bf41c796edf8ea517cf76d6d61402974c629e0239 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2020-11.zip | 90 | 9b02376eaa04be4ec2e201b492ef2a3c34dc61542492c715b5cea5dec5f01d36 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2020-12.zip | 93 | f99267a3fef35dd201e76c8338be877fb52883376b4cd0acb890a1387de0b0d4 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2021-01.zip | 93 | 4c18c1df8904dea9770aeba5326d26b3fa9a3ffac4891f5f7125d4be2da847c0 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2021-02.zip | 84 | 15e9a939f253a11fc1af2858bb3844f3d39019ccf7efa66a9456f0f60afba3dd | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2021-03.zip | 93 | 2bcaadc8206cb8d76a26f0f3cbf97020b747545b0e75c3dd8a3b195b435478a5 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2021-04.zip | 90 | 2fee34e8b9b6e828d01bab0df1c67104f7a98f3c063668c8db627b802ffa5a95 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2021-05.zip | 93 | 21809ef6691a1441bd55ba4af4494a038d1a399ae0ae432e80cb41b47d71f3bd | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2021-06.zip | 90 | 8e58ccf8f52c69c55754492daafadab92d4ca8c8bd027f4532582d06e9f36063 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2021-07.zip | 93 | f8f538bedf642052e428cd25f3134784de6e62a136e76f6a07ea6e79dfc9c39d | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2021-08.zip | 93 | 0120b284bde23d077e1e26e5e4b56fd3e2d1d82a3a7fe0e9de26825b9fc9c0db | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2021-09.zip | 90 | 4b4a94cdafbb8fea7762c266aa79b183700b7c9dcf7e981f7fdbe9372f2eec66 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2021-10.zip | 93 | 4dfb8698f6951b2c66229e1c687977eae0778bb703d6268232da2ceb3e9b5e6d | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2021-11.zip | 90 | d9a7e22a237717f23d4b0505f14613359b7ea7831b23a78653a891cbbe3d521c | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2021-12.zip | 93 | 788d5c57e7cbc8e6b94ed4d7672618a85311edf1d7f0888083410d0d3389d811 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2022-01.zip | 93 | 9f5bd01450b05a8c5e48cdc99fa147e85c82ecf7ee7919fa543a4e6039a2b98d | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2022-02.zip | 84 | 9c35e30327ac8915cc1333415b7d5018425781c81918e349d26b734525fcdfe5 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2022-03.zip | 93 | 3de0714a2b2582029b32147815298b6e67e972e776ca3f68a4208823b4109404 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2022-04.zip | 90 | 7c306ac8b6275a857b064916080e0b6ec502b25a4501c84c3fd2c0b077425de3 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2022-05.zip | 93 | c458330243c9d8e048ffc7168c9e3c077c01bb82b1644097a4893fee34069b78 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2022-06.zip | 90 | f6f3a69b656b91500b41501a230e663ccc3c1a65f46273595b00682d8f6fabb1 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2022-07.zip | 93 | 17826e5591af8660a7fed74d60e24eee77c822cf0d901dd8af355a10a36699aa | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2022-08.zip | 93 | a2680549de5e087566f4d323b3a812c2b9863528c6bc49b0e551cb42c381bb4d | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2022-09.zip | 90 | 816e4de946d9f854cc457c86ca396b9cb49b46e80cf44941b59b9ad2124f2ef8 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2022-10.zip | 93 | e434c29eb544cc57ff574e38685535bb7d04703aee54bc5d52f53cea372810e6 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2022-11.zip | 90 | 4f4e52f176f69e99353959d287874a4d4a135b5bb4ea85514dd5a3e65958b2d7 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2022-12.zip | 93 | 8cd0e885d63b85ee602d80eaae956f9ee3e0e25db264eb5c74026a9ae0d71f4e | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2023-01.zip | 93 | 5647d5978092d220eb14e11c7854d86815d0eb6204197e37b4808cc599e986f3 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2023-02.zip | 84 | 7da37820c15fb08600ae668551d0b724326b8f71d761582990721059280a221b | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2023-03.zip | 93 | 5110b60cbbc5f26048ce02575c26444ea2ed497baed9a5609e118359e1ca3b51 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2023-04.zip | 90 | fa3a3cf7c3b8285687ae8c8014eed8bc58ad3ceb33ccb62ff4298048213c0e6c | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2023-05.zip | 93 | bf890ea68d979942ed296b058390eb98b0b495547fee2117d3b76d5e7f629b24 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2023-06.zip | 90 | b3ddac1309f9a684f4e811776a6c09fb2239bb8d1ae0ff4bd342a1c32a5e171f | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2023-07.zip | 93 | 82577976d8acd886fda84179ee38c9e7ef445732c3b6a062d6ffd2a9e3cc30bf | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2023-08.zip | 93 | cf749429c366cef3302a804b3e702937e5f1a77aeddc5b628dca7da547a8935a | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2023-09.zip | 90 | 41ac7eb67a46d14d97daec4c37e8229df5ac6b165639ad4b2c54bc7374930341 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2023-10.zip | 93 | ccaf4474f0dc94adedd4330c14995f338186caa2cc9fd0d2e2c55f74cf263a5c | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2023-11.zip | 90 | 153ec1450eb5d999ce253e2c7ca2e81b79a523ff52dd18b14faefab8212b999b | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2023-12.zip | 93 | 91bdf41566cebb86c6f0e3646b0037de9c22e14ee2f592c5722c7e4a19c91119 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2024-01.zip | 93 | 5a71469b0b363886df904e784dddefc484dd943334b1fb7454713ce4ed715a4b | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2024-02.zip | 87 | 915fad950c48935f3875d88992b8d78290bc8a6fada44408e3ed14aef9a56670 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2024-03.zip | 93 | e9c1d0f3e7e3b493277c7f826afb223482d56bdc7611144d398ac10e47307907 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2024-04.zip | 90 | b54c9f05af116ccd921b32b25960ae26954c4983992d44f2390bf1de08b2c724 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2024-05.zip | 93 | 8350ab4d61b12ec61539611e30809039f54814213bc4c937609360b1ff28b5e0 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2024-06.zip | 90 | def13f4a478c28b0111fb24c57f95fcee80e71982ed74f12e465d20d328e2275 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2024-07.zip | 93 | 9d236281ab6430250ad2b472cbbf03812a40aed42e73c8339fc6be55a2417a82 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2024-08.zip | 93 | e17684bc761924eb5e1912c52cfa997eddeb99da303e68e28f6f37369f672b9d | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2024-09.zip | 90 | ffb6e7441053137cb7ca81cc83bcdd996612f7dbb15aa2e168a7ee521f8cbbca | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2024-10.zip | 93 | 2124978c335473a5d9c0f0e9f238193d56c21ac7e250e065a36e9d1201beb049 | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2024-11.zip | 90 | 636a4c7c86445c2774b4eae8598c480fcbc57de7dde5d40f6937c7fac510797c | verified |
| monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-2024-12.zip | 93 | 11a0847e8aacb32eeb725611fda4fe6a8419c03eb0c16e14dfc3b9287e78ecc9 | verified |
| monthly/klines/BTCUSDT/1h/BTCUSDT-1h-2020-01.zip | 744 | 512a1d725c8df97a1bbbee4f118e730e9628500a8f271c9e59d2a7fc5fbfcfcc | verified |
| monthly/klines/BTCUSDT/1h/BTCUSDT-1h-2020-07.zip | 744 | f116be7c0a36e71f771ae4987b95e1f6d098dc0dae3b71154c12e7c390cf1a4c | verified |
| monthly/klines/BTCUSDT/1h/BTCUSDT-1h-2021-01.zip | 744 | 00de1eb2f3e3bc7f21b7ab321f1681385726fe7ba55306a7337acfd8f81fedfa | verified |
| monthly/klines/BTCUSDT/1h/BTCUSDT-1h-2021-07.zip | 744 | 97241c02191fd4694daf9836269e6f8ed04ef5bf858414de5a3354678552b54d | verified |
| monthly/klines/BTCUSDT/1h/BTCUSDT-1h-2022-01.zip | 744 | 5281a9c866e7d54b0a5b5e6a7dad5575ad7b96df67f05f74d614c54190ffff5f | verified |
| monthly/klines/BTCUSDT/1h/BTCUSDT-1h-2022-07.zip | 744 | 72060f8608459b04817f652cbb945be28afef0ae54ccf38113911c194630c184 | verified |
| monthly/klines/BTCUSDT/1h/BTCUSDT-1h-2023-01.zip | 744 | b9ac60cc3ffc1e16db96ca2314120ff7531988108ebef1733ee54234f4fedf7f | verified |
| monthly/klines/BTCUSDT/1h/BTCUSDT-1h-2023-07.zip | 744 | ae9ebc03dff2bdeb805a1401b5cf1256b2b84283f5f9d92b1f454f33b223f499 | verified |
| monthly/klines/BTCUSDT/1h/BTCUSDT-1h-2024-01.zip | 744 | bf673f3d10804a951e8bac56dd2473486f113025971d43ebe5258ec40f9bfeb3 | verified |
| monthly/klines/BTCUSDT/1h/BTCUSDT-1h-2024-07.zip | 744 | 920aacb84b2745ee8f31806a753cdc5b2d672e6814d9c50c0bf524ad45eb5611 | verified |
| monthly/klines/BTCUSDT/4h/BTCUSDT-4h-2020-01.zip | 186 | f9b28212bf6f8a3a21c17274090ddcb9ce1deb3b9c9e10ba1c7f8829e5914cb4 | verified |
| monthly/klines/BTCUSDT/4h/BTCUSDT-4h-2020-07.zip | 186 | cd1efbb9e0a8b9cc7b82a86a446afcd00d3e1bd618a62297653eb3763f9cd07a | verified |
| monthly/klines/BTCUSDT/4h/BTCUSDT-4h-2021-01.zip | 186 | 0013f302159ee46ad4f81dbd44b595df8f4d764de88b64273b79d01b4f333e23 | verified |
| monthly/klines/BTCUSDT/4h/BTCUSDT-4h-2021-07.zip | 186 | 951590c2ff4f4c69d4ad0d72f53e6a3d287ba667dcec099ac9afcb7d5635fd22 | verified |
| monthly/klines/BTCUSDT/4h/BTCUSDT-4h-2022-01.zip | 186 | 600262e137d855af1fb005a605477dda53ae784e682c00ad8ec5a86066c565f6 | verified |
| monthly/klines/BTCUSDT/4h/BTCUSDT-4h-2022-07.zip | 186 | 1f66bb3de104e5ce6b568bcc16e466060446a6fb8d6fd46f9b9490be8259f134 | verified |
| monthly/klines/BTCUSDT/4h/BTCUSDT-4h-2023-01.zip | 186 | 4475545f9db058f7722538ced9a1c135cd41889abb9eb252bedaac1aaee1916b | verified |
| monthly/klines/BTCUSDT/4h/BTCUSDT-4h-2023-07.zip | 186 | 30cc6dbc5ef4eac56021a27c2323b4359a143ca36dc7cce5574616e185caf9ad | verified |
| monthly/klines/BTCUSDT/4h/BTCUSDT-4h-2024-01.zip | 186 | 4f971989eb615ec46d21b7f1730eccf95e133c24c9a9d81faabbc12f89f01dee | verified |
| monthly/klines/BTCUSDT/4h/BTCUSDT-4h-2024-07.zip | 186 | a3245611dcc9b6a7dc4a3a134907e8a9dd3ae422c34cb1a5bda475cdae3f4d91 | verified |
| monthly/klines/ETHUSDT/1h/ETHUSDT-1h-2020-01.zip | 744 | fb4840ec9ce7248ec4d82ce4bf3e9ca50872a3ad6b6ab4e3720f218f5f3a6021 | verified |
| monthly/klines/ETHUSDT/1h/ETHUSDT-1h-2020-07.zip | 744 | e315992b16103f4ec06168ebf6a4b7f892c1089f762b4cf51006a328e16e115f | verified |
| monthly/klines/ETHUSDT/1h/ETHUSDT-1h-2021-01.zip | 744 | 52b01b6937e57c3299003a91ec93fe8c2560b1ee6cacb24a60c110bf696b6118 | verified |
| monthly/klines/ETHUSDT/1h/ETHUSDT-1h-2021-07.zip | 744 | bd4ffb6a1e7eb374915222129b5270ff0e7eb94c5b355ecc75ba491e4cc7b0b9 | verified |
| monthly/klines/ETHUSDT/1h/ETHUSDT-1h-2022-01.zip | 744 | 6d96a19efda6917a3912377ef8e1a5eadc8f1a273f91afa069ae70bd679301bc | verified |
| monthly/klines/ETHUSDT/1h/ETHUSDT-1h-2022-07.zip | 744 | 07781d1411a4b793ca5c4daaee70c9e2c1a3200fe12c954c39b3ad6c37badd42 | verified |
| monthly/klines/ETHUSDT/1h/ETHUSDT-1h-2023-01.zip | 744 | 247b85e0a8806e139f263831445e1d7bb91f9f56e6ab32e1f285038cdd1ceff4 | verified |
| monthly/klines/ETHUSDT/1h/ETHUSDT-1h-2023-07.zip | 744 | 911d3674c71a561df5ca5085426e9c61195bf5669bc7da7488ec9548ae476ca1 | verified |
| monthly/klines/ETHUSDT/1h/ETHUSDT-1h-2024-01.zip | 744 | 2f3d1a6d9292f13b1d6cf86716cbda5b3f6119a310daed1dde5ee3d0d71e2fab | verified |
| monthly/klines/ETHUSDT/1h/ETHUSDT-1h-2024-07.zip | 744 | 8cc8d8b6ef13fa0393f53690e5d569afb8a50488e4d7852e20ac22d7bcf17cf5 | verified |
| monthly/klines/ETHUSDT/4h/ETHUSDT-4h-2020-01.zip | 186 | 648ea14d5c47bb1f185af66f00fa5eebf4ee4f501abd6b5e7df9317c73b77661 | verified |
| monthly/klines/ETHUSDT/4h/ETHUSDT-4h-2020-07.zip | 186 | d33ea9f173375edf4333e0c0ba6b372f3244a25fcda46eedd0711f3694ec565f | verified |
| monthly/klines/ETHUSDT/4h/ETHUSDT-4h-2021-01.zip | 186 | d2ecce9ab2bc4892b9b46b0bb5ec7e6dfce18fcbb2b7b7297f07d99f20bb3439 | verified |
| monthly/klines/ETHUSDT/4h/ETHUSDT-4h-2021-07.zip | 186 | fbea9dba21d039803723702253eaa2b3dd32fae799089c0f3137d81cc2b2726e | verified |
| monthly/klines/ETHUSDT/4h/ETHUSDT-4h-2022-01.zip | 186 | aefdb47655576c8bfd25d19e4c4aac732770742b5c36da36d7bc74a373b5da0b | verified |
| monthly/klines/ETHUSDT/4h/ETHUSDT-4h-2022-07.zip | 186 | 88dab76352aee69e76cf4419c897b95cec71da1728c980c08180e7eadfbc113a | verified |
| monthly/klines/ETHUSDT/4h/ETHUSDT-4h-2023-01.zip | 186 | 30c540ffe42118a38af792537f31ff1fc5718222ff2690e3c15e0bb7eb900d78 | verified |
| monthly/klines/ETHUSDT/4h/ETHUSDT-4h-2023-07.zip | 186 | f7fd7c8360c8f9a82dbe9497ce0a82da6870c3da1d661fc131be918cd04d2c82 | verified |
| monthly/klines/ETHUSDT/4h/ETHUSDT-4h-2024-01.zip | 186 | 12565385909a9a2f856bb2b17d0b2322a73bfcf4477dd39aa30ce60cc0535e59 | verified |
| monthly/klines/ETHUSDT/4h/ETHUSDT-4h-2024-07.zip | 186 | 808d33dfc19649130a085767ed808df41d1526b6ec581042c2dd72c60586a6e0 | verified |
| assembled/BTCUSDT_klines.parquet | 175392 | a71eefa043ccc201bdbdd98d76087540878ab892bbdb91b8065bcc26ecc76585 | — |
| daily/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2020-01-19.zip | 95 | e5d6673d643a450429fc153eff3841c3bcbc804fb910469e18edb1c93a78511b | verified |
| daily/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2021-07-01.zip | 96 | 75b3c9a7306a8c1e1c9dac0d95992b0a25854c48b075b2c144a5c5c0394f4096 | verified |
| daily/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2021-07-24.zip | 96 | c2963c66258ce2b468e56918b10777806fe3601f8e78b712243f91058d8e60d0 | verified |
| daily/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2021-07-25.zip | 96 | 0d2b4f4ef19bfd5621c6058d4eb2a52eb299f0e205b4f7539e0a5d95ef7ba75c | verified |
| daily/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2021-07-26.zip | 96 | cd5ba694e2fe7c6c748552acc0b410115763fb118af769e4bb377c1f6b95d078 | verified |
| daily/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2021-07-27.zip | 96 | 360374f0bc05aec0349db1852d9afca51f79a030b8ae3faeff55afe86c954eaa | verified |
| daily/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2022-07-31.zip | 96 | 19743226a41125aa9998031096513ccbe579fb5655eb9f62429a799b98d7974b | verified |
| daily/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2022-10-02.zip | 96 | db3d4ab9e4ee8ef85001e91fe3bbe1dbfd86e5c4a52ddbe934083c6c05f402e3 | verified |
| daily/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2023-02-24.zip | 96 | 5a1342f3c9db4c6454eb3ac92782d3208523d918c15b12bc9db60942fe48d210 | verified |
| daily/markPriceKlines/BTCUSDT/15m/BTCUSDT-15m-2023-11-10.zip | 95 | 85318cd69695ab34afa2b03f5c565700177305914587aee9029a00914e54f004 | verified |
| rest/markPriceKlines/BTCUSDT/1579439700000_1579439700000_15m.json | 0 | 4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945 | — |
| rest/markPriceKlines/BTCUSDT/1699587900000_1699587900000_15m.json | 0 | 4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945 | — |
| assembled/BTCUSDT_markPriceKlines.parquet | 175390 | a3a5c5ca950070cb15d25efb29980831dc42a8560ee74898c26c05d74de80b11 | — |
| assembled/BTCUSDT_fundingRate.parquet | 5481 | bd40f4b0a09442014f6be26fdf8fa467d5c46cfad4a0a78499b4779106a0ae49 | — |
| assembled/ETHUSDT_klines.parquet | 175392 | ad2379f2e467cf6f86c86cc0b156a4cf6016d61b8fed389ce81dde509d5367d6 | — |
| daily/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2020-01-19.zip | 95 | 0c23a2719c368c7984c9d22adf96ecaea2ce8ba9355b9a029acfb7bf1d2e700e | verified |
| daily/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2022-10-02.zip | 96 | 5b6c86a1c826b51a49a32c297d6ef33340e98fd0ef2e2f05de2e4dbedf4be677 | verified |
| daily/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2023-02-24.zip | 96 | ba562a1e4e9b50eb975baa212bb3147df9c2c5e00080f86d731768629a2aee71 | verified |
| daily/markPriceKlines/ETHUSDT/15m/ETHUSDT-15m-2023-11-10.zip | 95 | 32ab985e6f3e85f8ff3a6bda82c2583d6ae66896de4adfd68759d08daaad3784 | verified |
| rest/markPriceKlines/ETHUSDT/1579439700000_1579439700000_15m.json | 0 | 4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945 | — |
| rest/markPriceKlines/ETHUSDT/1699587900000_1699587900000_15m.json | 0 | 4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945 | — |
| assembled/ETHUSDT_markPriceKlines.parquet | 175390 | e650eeecec57f5d0ca46021d74c38427c330ea32362e0712888c8b5e9a2338b1 | — |
| assembled/ETHUSDT_fundingRate.parquet | 5481 | a96c358c75d738d71f11b5df767c57c4e64b41d20c20564bafd93154ffb318a8 | — |

</details>

**Verification passed** subject to the untradable intervals listed above.
