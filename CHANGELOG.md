# Changelog

Generated from Git history by `python scripts/generate_changelog.py`.
Each release lists its non-merge commits, newest first, except commits
that change only CHANGELOG.md; dates are tag dates in UTC.

## [3.6.0](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.5.9...3.6.0) - 2026-12-18

- docs: split README into docs/ guides, add Korean docs, drop unused templates ([7092422](https://github.com/call518/MCP-PostgreSQL-Ops/commit/70924229688c851576915068240fd8ca539f5586))
- feat(tools): add get\_configuration\_advisor for settings checked against activity ([dccdde6](https://github.com/call518/MCP-PostgreSQL-Ops/commit/dccdde6dde1f2d255adf1e9277aff87e62be2270))

## [3.5.9](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.5.8...3.5.9) - 2026-12-14

- feat(tools): run every query in a READ ONLY transaction ([e7373a7](https://github.com/call518/MCP-PostgreSQL-Ops/commit/e7373a71a9bdc83e02981eb653193b809348ad3d))
- docs: explain how to read the test results in README ([26359f4](https://github.com/call518/MCP-PostgreSQL-Ops/commit/26359f46e7aea9e79f126bbd1b81bfba7bc5aa53))

## [3.5.8](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.5.7...3.5.8) - 2026-12-13

- test: skip the primary's standby check when no standby is running ([fe8577a](https://github.com/call518/MCP-PostgreSQL-Ops/commit/fe8577aa55b3bf7c468401dce71bfd97a4e2acc7))
- docs: move CONTRIBUTING.md to the repository root ([7b00ac0](https://github.com/call518/MCP-PostgreSQL-Ops/commit/7b00ac00013685994eaa6ee866f2a703c42d7989))
- test: run pooler and standby tests on every PostgreSQL version ([8debfb4](https://github.com/call518/MCP-PostgreSQL-Ops/commit/8debfb46ee83faf67d618bcd813ea0f8ae23e2b1))
- fix(tools): gate WAL receiver LSNs and leader\_pid on PostgreSQL 13 ([46b9b56](https://github.com/call518/MCP-PostgreSQL-Ops/commit/46b9b5621f65316e88d8c1232a04efd29abce59c))
- docs: bring contributor docs and templates up to date ([6eb8262](https://github.com/call518/MCP-PostgreSQL-Ops/commit/6eb82626839a538aa71a59db048b80e6d2571b4d))

## [3.5.7](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.5.6...3.5.7) - 2026-12-13

- test: run pooler and standby tests in the one-command test run ([af1e7ec](https://github.com/call518/MCP-PostgreSQL-Ops/commit/af1e7ec4359974414cd6d8db525fc55b9a76cd32))
- test(poolers): run every tool through PgBouncer, Pgpool-II and ProxySQL ([6641ac4](https://github.com/call518/MCP-PostgreSQL-Ops/commit/6641ac4e952a45fc1f948a5f072e1d8e698fc782))
- fix(tools): never wait on locks, size by OID with estimates, follow extension versions ([0c3f86a](https://github.com/call518/MCP-PostgreSQL-Ops/commit/0c3f86ac368830a8dd7fb1ff999ae434df468da4))

## [3.5.6](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.5.5...3.5.6) - 2026-12-12

- Fix LICENSE ([c76c206](https://github.com/call518/MCP-PostgreSQL-Ops/commit/c76c206486430524114c26c9994b82413c0efa1a))
- chore(release): add the upcoming version to CHANGELOG.md before tagging ([a82390c](https://github.com/call518/MCP-PostgreSQL-Ops/commit/a82390c10fea5f862793c01e17a1b24324a0cefe))
- chore(release): add CHANGELOG.md generated from release tags ([70feed2](https://github.com/call518/MCP-PostgreSQL-Ops/commit/70feed22bb81ff0874c3599120e83611981085da))
- chore(release): list commits newest first with UTC author dates ([8a9b76a](https://github.com/call518/MCP-PostgreSQL-Ops/commit/8a9b76a5abcc042d2c0fdd5826b07687c37f0431))

## [3.5.5](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.5.4...3.5.5) - 2026-12-11

- fix(tools): show NULL, not 0, for bgwriter checkpoint columns on PG 17+ ([017a2c1](https://github.com/call518/MCP-PostgreSQL-Ops/commit/017a2c13d52ef840a762ee885bf8337ed74207b4))
- Show toast\_hit\_ratio\_percent as NULL without a TOAST table ([6441ad6](https://github.com/call518/MCP-PostgreSQL-Ops/commit/6441ad682f031719afb665925ec7905bcdafe7fc))
- Fix I/O statistics with NULL counters (follow-up to #96) ([29b0fe7](https://github.com/call518/MCP-PostgreSQL-Ops/commit/29b0fe7145ceb95aa340628b8652eafe0ffc3189))

## [3.5.4](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.5.3...3.5.4) - 2026-12-09

- chore: follow-ups from review of #93, #95 and #98 ([11fdd43](https://github.com/call518/MCP-PostgreSQL-Ops/commit/11fdd43de6db708544e1554334c64dea5bcebd44))
- fix(tools): report failed optional sections with their error ([40118c8](https://github.com/call518/MCP-PostgreSQL-Ops/commit/40118c87e6e7ad66dccee8a372d5e2c50624dd49))
- tests: allow integration tests against existing servers without Docker ([3b4f4c0](https://github.com/call518/MCP-PostgreSQL-Ops/commit/3b4f4c062099b0f00b869f98a8967e0a54b38543))
- docs: document PGSSLMODE and PGSSLROOTCERT for TLS connections ([a675fc8](https://github.com/call518/MCP-PostgreSQL-Ops/commit/a675fc8d01d47066a572634bf79592b9d5d06dd5))
- Set package description and keep pre-commit out of runtime dependencies ([8acba01](https://github.com/call518/MCP-PostgreSQL-Ops/commit/8acba0118e1d8a615f2829c501dc8a36f4c92f09))
- Fix hours\_since\_\* queries ignoring days ([422076f](https://github.com/call518/MCP-PostgreSQL-Ops/commit/422076f3e02435099b27437ea16b5ebabb47f57f))
- Fix get\_io\_stats ordering when pg\_stat\_io counters are NULL ([82f0049](https://github.com/call518/MCP-PostgreSQL-Ops/commit/82f0049656f07a78f69aae7e4e51aaec1c4b4469))
- Fix millisecond time columns shown as seconds in format\_table\_data ([d613b73](https://github.com/call518/MCP-PostgreSQL-Ops/commit/d613b73d5dc3ba4ee1e3397334336d684ab40431))
- Fix per-backend WAL query on PostgreSQL 18 ([fdfd92a](https://github.com/call518/MCP-PostgreSQL-Ops/commit/fdfd92a761a4e5143f19585bb11bf3c6c5ae727a))
- Add unit test for get\_wal\_status on standby ([d09bf30](https://github.com/call518/MCP-PostgreSQL-Ops/commit/d09bf30f5863d6568944dec5fefa40b6abce5474))
- fix(wal): make get\_wal\_status work on a standby ([38e8bda](https://github.com/call518/MCP-PostgreSQL-Ops/commit/38e8bdadd812e62739f4b432969ce8a584dc1fed))
- Quote schema and table names passed to size functions and regclass ([23c6660](https://github.com/call518/MCP-PostgreSQL-Ops/commit/23c666055079cfeb5e29bfe570df9fac962bb9ad))
- chore(deps): bump filelock from 4.2.1 to 4.3.0 ([a418a20](https://github.com/call518/MCP-PostgreSQL-Ops/commit/a418a20b2bea82063347137102383be803498271))

## [3.5.3](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.5.2...3.5.3) - 2026-12-05

- fix(server): run streamable-http stateless and stop caching fallback version ([0f62e85](https://github.com/call518/MCP-PostgreSQL-Ops/commit/0f62e852633131b36d88c90090777c99431e2eca))
- docker(deps): bump rockylinux from 9.3 to 10.3 ([0938c55](https://github.com/call518/MCP-PostgreSQL-Ops/commit/0938c55f2a1def21da80e64ba1541c6d552d8421))
- ci(deps): bump dnspython from 2.9.0 to 2.9.2 ([0d8bf12](https://github.com/call518/MCP-PostgreSQL-Ops/commit/0d8bf12373dd0ee1c907cf936ad273ac2b50448b))
- ci(deps): bump opentelemetry-api from 1.45.1 to 1.45.2 ([0892fb6](https://github.com/call518/MCP-PostgreSQL-Ops/commit/0892fb608f0881cfd7878cfa5b3f2e78e68f098b))

## [3.5.2](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.5.1...3.5.2) - 2026-11-13

- Update MCPB Icon Image and Display Name ([75a3bc6](https://github.com/call518/MCP-PostgreSQL-Ops/commit/75a3bc602f52e9ab0a2d8b7e110d0ff62297086a))
- Update AGENTS.md ([74033ce](https://github.com/call518/MCP-PostgreSQL-Ops/commit/74033cea4ecac595817ba8623eda12ae6756eafe))
- Add AGENTS.md ([54c9844](https://github.com/call518/MCP-PostgreSQL-Ops/commit/54c9844fff4814a23139799302fbeae167d0ef45))

## [3.5.1](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.5.0...3.5.1) - 2026-11-12

- feat(server)!: replace prompt template with server instructions ([9d88fb3](https://github.com/call518/MCP-PostgreSQL-Ops/commit/9d88fb3dbe314350e7f4b687c9420d4f040d8130))
- ci(test): run all unit test modules in the Unit Tests job ([cac7b15](https://github.com/call518/MCP-PostgreSQL-Ops/commit/cac7b159f8ae71d123575f6e67aadc75ca8ac86b))

## [3.5.0](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.4.9...3.5.0) - 2026-11-12

- fix(schema): read FKs from pg\_constraint in table relationship tools ([2892140](https://github.com/call518/MCP-PostgreSQL-Ops/commit/2892140078c10ed466b9ce731451f98fdb7d5845))

## [3.4.9](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.4.8...3.4.9) - 2026-11-12

- Apply wait\_event\_type filter to get\_wait\_events session summary on PG 17+ ([67af7df](https://github.com/call518/MCP-PostgreSQL-Ops/commit/67af7df09b69716bf60aae4f1afa5b552c0fbdbd))
- fix(schema): scope constraint lookups in get\_table\_schema\_info to the table ([a5f3586](https://github.com/call518/MCP-PostgreSQL-Ops/commit/a5f358696bca7d41df3e45542dd4bcdfa57ba857))
- fix: scope pg\_class joins by schema in get\_table\_schema\_info ([b72b31c](https://github.com/call518/MCP-PostgreSQL-Ops/commit/b72b31ca34c8da7b2f4889c4b84b7452abe1f40e))

## [3.4.8](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.4.7...3.4.8) - 2026-11-11

- docs(openwebui): document required API Type for OpenAI connections ([b86c9f5](https://github.com/call518/MCP-PostgreSQL-Ops/commit/b86c9f59c724061f38594f249aff4e391812540c))
- docs(config): simplify sample PostgreSQL password ([ce11e44](https://github.com/call518/MCP-PostgreSQL-Ops/commit/ce11e4440e274aa79a0764e63ec5145b3d2344b2))

## [3.4.7](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.4.6...3.4.7) - 2026-11-11

- fix(mcpb): pin Python 3.12 runtime and improve OpenWebUI setup ([f0fcdcf](https://github.com/call518/MCP-PostgreSQL-Ops/commit/f0fcdcf67b20f69df4b6160567a2391d5760dc58))
- Update docker-compose.yml ([fda12a7](https://github.com/call518/MCP-PostgreSQL-Ops/commit/fda12a7a292d702eedb3376500e741c91d5d01a5))
- Update docker-compose.yml ([fcd7292](https://github.com/call518/MCP-PostgreSQL-Ops/commit/fcd72929315143206388fead3cc216447700bef9))

## [3.4.6](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.4.5...3.4.6) - 2026-11-11

- feat(deploy): modernize OpenWebUI and MCP Docker setup ([fef7dcc](https://github.com/call518/MCP-PostgreSQL-Ops/commit/fef7dcca2c8d27e15c003189da2e1dfd7cd4a44a))

## [3.4.5](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.4.4...3.4.5) - 2026-11-11

- feat(release): attach MCPB bundle to GitHub releases ([bbcc181](https://github.com/call518/MCP-PostgreSQL-Ops/commit/bbcc181f4e80cf49c2854127bf20b49c7beb2cf2))

## [3.4.4](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.4.3...3.4.4) - 2026-11-02

- ci(deps): bump dnspython from 2.8.0 to 2.9.0 ([3417829](https://github.com/call518/MCP-PostgreSQL-Ops/commit/341782988546e9b8da988b556485d37a3040d0b9))
- fix(deps): update dnspython to 2.9.0 to fix CPU exhaustion ([47bfa70](https://github.com/call518/MCP-PostgreSQL-Ops/commit/47bfa707d8ba22a264219fab7c285c9ccdff4558))
- ci(deps): bump authlib from 1.6.12 to 1.9.1 ([fb9c49f](https://github.com/call518/MCP-PostgreSQL-Ops/commit/fb9c49ff71fe5495ecfb8e93041f42b546cb0976))

## [3.4.3](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.4.2...3.4.3) - 2026-10-25

- ci(deps): bump opentelemetry-api from 1.40.0 to 1.45.1 ([4e3beef](https://github.com/call518/MCP-PostgreSQL-Ops/commit/4e3beef8ecbc6f4bcb79dc667c5095df6c6f122a))
- ci(deps): bump fastmcp from 3.2.0 to 3.4.10 ([a59edaa](https://github.com/call518/MCP-PostgreSQL-Ops/commit/a59edaaa5897913b56117a17b460d85491fd9dc2))
- fix(deps): resolve four Dependabot alerts in uv.lock ([6d4fcd8](https://github.com/call518/MCP-PostgreSQL-Ops/commit/6d4fcd8fcbf443318f1221ad01d8311da97dcf01))
- ci(deps): bump filelock from 3.29.0 to 4.2.1 ([852bb36](https://github.com/call518/MCP-PostgreSQL-Ops/commit/852bb361497fe925233d888375fb252aaed4a141))
- ci(deps): bump virtualenv from 21.7.13 to 21.14.13 ([e160212](https://github.com/call518/MCP-PostgreSQL-Ops/commit/e160212b4474e54719931ed8f830f09449e8d03f))
- docs: add MCPVault badge to README ([d0fd447](https://github.com/call518/MCP-PostgreSQL-Ops/commit/d0fd4476b67b9137585bbe2ad7f8b7b354b04dfc))

## [3.4.2](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.4.1...3.4.2) - 2026-10-24

- docs: remove tagged release workflow details from README ([0b8e727](https://github.com/call518/MCP-PostgreSQL-Ops/commit/0b8e72718a54b7db8b4997f0828e4498c3366eae))
- fix: restrict release tags to numeric major.minor.patch versions ([d4f4fec](https://github.com/call518/MCP-PostgreSQL-Ops/commit/d4f4fec8675551c2bb181a240aecea5405a32482))

## [3.4.1](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.4.0...3.4.1) - 2026-10-24

- ci: publish GitHub releases after tagged package deployments ([040ffed](https://github.com/call518/MCP-PostgreSQL-Ops/commit/040ffedb6a319f1cd3ceec18f5ec489bac8a41e1))
- ci(deps): bump mcp from 1.28.1 to 1.30.0 ([c0b415b](https://github.com/call518/MCP-PostgreSQL-Ops/commit/c0b415b2420793a78975eb56fc69442726f25881))
- docs: fix tool usage example links in README ([9f7887d](https://github.com/call518/MCP-PostgreSQL-Ops/commit/9f7887da0c8a146f97d70515aa02d4a95468ed66))
- Fix DeepWiki Badge Image ([1cacd22](https://github.com/call518/MCP-PostgreSQL-Ops/commit/1cacd2217e5b16af7492b111fae713606b00a1d9))

## [3.4.0](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.3.9...3.4.0) - 2026-10-09

- Fix Docker dependency in unit tests and update testing docs ([290b364](https://github.com/call518/MCP-PostgreSQL-Ops/commit/290b364e43b7b9174f1b4b7969e48af8ab3dc3f6))
- Accept null for optional tool arguments that default to None ([d0c8ac3](https://github.com/call518/MCP-PostgreSQL-Ops/commit/d0c8ac35295346b123bbe07ef1d0b223e8b4270a))
- ci(deps): bump urllib3 from 2.7.0 to 2.8.0 ([3e25568](https://github.com/call518/MCP-PostgreSQL-Ops/commit/3e255683aa0606db5862bd43901e7c78f6544aa5))
- ci(deps): bump virtualenv from 21.2.4 to 21.7.13 ([0dbbfc5](https://github.com/call518/MCP-PostgreSQL-Ops/commit/0dbbfc51e56bed6cb314266d434760f4c60d5fe3))
- ci(deps): bump pyjwt from 2.13.0 to 2.15.0 ([af9a0f8](https://github.com/call518/MCP-PostgreSQL-Ops/commit/af9a0f8ece885ab4f73eec2c4204c13c400727f4))
- ci(deps): bump anyio from 4.11.0 to 4.14.2 ([87419a7](https://github.com/call518/MCP-PostgreSQL-Ops/commit/87419a78654a6fdb177f40d9c4eef0d8ebe37bc6))

## [3.3.9](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.3.8...3.3.9) - 2026-09-14

- ci(deps): bump cryptography from 48.0.1 to 50.0.0 ([4505c65](https://github.com/call518/MCP-PostgreSQL-Ops/commit/4505c6570ba8d1e44c56d900e6438db9aacda1ce))
- chore(deps): bump setuptools to 83.0.0 ([c4c0c95](https://github.com/call518/MCP-PostgreSQL-Ops/commit/c4c0c9587a07cd19548f992014d51d7352492a7e))
- Add MCP Toplist rank badge ([8f140f6](https://github.com/call518/MCP-PostgreSQL-Ops/commit/8f140f674a5dd4947cf18f683519f6d06c5b2706))
- ci(deps): bump actions/setup-python from 6 to 7 ([94aaa98](https://github.com/call518/MCP-PostgreSQL-Ops/commit/94aaa98881755c0c3b85269790d7df7bafb044de))
- chore(deps): bump mcp from 1.26.0 to 1.28.1 ([ba5d3ac](https://github.com/call518/MCP-PostgreSQL-Ops/commit/ba5d3ac46d8cf203dfd73ccb471f5d1282a68ca0))

## [3.3.8](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.3.7...3.3.8) - 2026-07-04

- ci(deps): bump actions/checkout from 6 to 7 ([465f2f4](https://github.com/call518/MCP-PostgreSQL-Ops/commit/465f2f48e71d7ee24b7487c3010e331461cfe70d))
- chore(deps): bump cryptography from 46.0.7 to 48.0.1 ([e79c52e](https://github.com/call518/MCP-PostgreSQL-Ops/commit/e79c52ed177cc429a4ccdd284f5b0d5939acc568))
- chore(deps): bump starlette from 0.49.1 to 1.3.1 ([872f38e](https://github.com/call518/MCP-PostgreSQL-Ops/commit/872f38ecb46f799e19fd8bc95f4f2ccbb0b563f1))
- chore(deps): bump python-multipart from 0.0.26 to 0.0.31 ([caec1cd](https://github.com/call518/MCP-PostgreSQL-Ops/commit/caec1cd006181752872727414d066b7eb8470a11))
- chore(deps): bump pyjwt from 2.12.1 to 2.13.0 ([72dd3e5](https://github.com/call518/MCP-PostgreSQL-Ops/commit/72dd3e5fe53012abe97ea5f8ee838a6e04bacc4a))
- chore(deps): bump idna from 3.10 to 3.15 ([54e90fb](https://github.com/call518/MCP-PostgreSQL-Ops/commit/54e90fb4cff2446deebaa1de22740f67636542b1))
- chore(deps): bump authlib from 1.6.11 to 1.6.12 ([381ef72](https://github.com/call518/MCP-PostgreSQL-Ops/commit/381ef72e2b68eaedc0dec4205f0fcc6b74a8a3ce))
- chore(deps): bump urllib3 from 2.6.3 to 2.7.0 ([d3bcefd](https://github.com/call518/MCP-PostgreSQL-Ops/commit/d3bcefdf05e0f23a62a65be36bed2ebda04db150))

## [3.3.7](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.3.6...3.3.7) - 2026-04-30

- chore: remove main.py and update versioning options in pyproject.toml ([86ca752](https://github.com/call518/MCP-PostgreSQL-Ops/commit/86ca752a48c7919c43a33a38b7a669a908f54632))
- fix: remove unused smithery badge from README.md ([61c0fd5](https://github.com/call518/MCP-PostgreSQL-Ops/commit/61c0fd595da8e06bf08a216eaf3630a62c6fc9c9))

## [3.3.6](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.3.5...3.3.6) - 2026-04-28

- chore: remove unused dev dependencies from pyproject.toml and uv.lock ([671792c](https://github.com/call518/MCP-PostgreSQL-Ops/commit/671792c31a0adec015d7e01cb34322970becf251))

## [3.3.5](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.3.4...3.3.5) - 2026-04-27

- refactor: simplify test execution instructions in README.md ([408ff9f](https://github.com/call518/MCP-PostgreSQL-Ops/commit/408ff9fbd0e221396f4198d02efdaee8b1b9131e))

## [3.3.4](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.3.3...3.3.4) - 2026-04-27

- fix: remove extraneous code block from README.md ([dbaed3f](https://github.com/call518/MCP-PostgreSQL-Ops/commit/dbaed3fe2bfc5b18f83fd9baf574897e72464365))
- chore(deps): add pre-commit and update uv.lock with new packages - Updated pyproject.toml to include "pre-commit\>=4.6.0" in dependencies. - Modified uv.lock to add new packages: cfgv, distlib, filelock, identify, nodeenv, pre-commit, and python-discovery. ([6867ba1](https://github.com/call518/MCP-PostgreSQL-Ops/commit/6867ba1bd4674960f02b9e2c0aeaffb50e23d724))

## [3.3.3](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.3.2...3.3.3) - 2026-04-25

- chore: update versioning strategy and dependencies in pyproject.toml and uv.lock ([97c187c](https://github.com/call518/MCP-PostgreSQL-Ops/commit/97c187c954285ccbd11c5bbf73b0d95fe63d5046))

## [3.3.2](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.3.1...3.3.2) - 2026-04-23

- chore: remove Nerq Trust Score badge from README.md - Affected file: README.md - Removed the Nerq Trust Score badge to streamline the documentation. ([300f59f](https://github.com/call518/MCP-PostgreSQL-Ops/commit/300f59fe0695db8947d90949381a8543603842c3))

## [3.3.1](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.3.0...3.3.1) - 2026-04-23

- chore(deps): bump python-dotenv from 1.1.1 to 1.2.2 ([be1d218](https://github.com/call518/MCP-PostgreSQL-Ops/commit/be1d218c4379640d3cad8ec0dc032ab29a477c5f))

## [3.3.0](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.2.9...3.3.0) - 2026-04-17

- chore(deps): bump authlib from 1.6.9 to 1.6.11 ([7386351](https://github.com/call518/MCP-PostgreSQL-Ops/commit/7386351d7dc2804adc4538892d4e8397146ed9df))
- chore(deps): bump python-multipart from 0.0.22 to 0.0.26 ([ce3eec5](https://github.com/call518/MCP-PostgreSQL-Ops/commit/ce3eec50ad17a09f9d6a0feda5f9a6d90881b894))

## [3.2.9](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.2.8...3.2.9) - 2026-04-14

- chore(deps): bump pytest from 8.4.2 to 9.0.3 ([d3eae43](https://github.com/call518/MCP-PostgreSQL-Ops/commit/d3eae43c2074abf6079478d69b77028975e8253f))
- chore(deps): bump cryptography from 46.0.5 to 46.0.7 ([1483690](https://github.com/call518/MCP-PostgreSQL-Ops/commit/1483690c6ab0e037e8cd01a9d432577a3f22247b))
- chore(deps): bump fastmcp from 2.14.2 to 3.2.0 ([3da58fb](https://github.com/call518/MCP-PostgreSQL-Ops/commit/3da58fbd0f384a0a7c2ebb6632afe0e1ad6aacfa))
- chore(deps): bump pygments from 2.19.2 to 2.20.0 ([e74035d](https://github.com/call518/MCP-PostgreSQL-Ops/commit/e74035db88bfecadc283fd17ddff2209765dafec))

## [3.2.8](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.2.7...3.2.8) - 2026-03-27

- chore(deps): bump requests from 2.32.5 to 2.33.0 ([b5d6303](https://github.com/call518/MCP-PostgreSQL-Ops/commit/b5d63030f5199bb4d2a05ee2076e0499eb878f1e))

## [3.2.7](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.2.6...3.2.7) - 2026-03-25

- ci(deps): bump astral-sh/setup-uv from 5 to 7 ([e1af6f4](https://github.com/call518/MCP-PostgreSQL-Ops/commit/e1af6f4eb907f29628d751792d025e97adc2180e))

## [3.2.6](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.2.5...3.2.6) - 2026-03-21

- feat: enhance test suite with Docker management and PostgreSQL initialization checks ([20971f8](https://github.com/call518/MCP-PostgreSQL-Ops/commit/20971f8cd5268f767fadbcebd24868cc305e7ed3))

## [3.2.5](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.2.4...3.2.5) - 2026-03-21

- feat: refactor test workflows to use 'uv' for dependency management and streamline function imports ([50e812c](https://github.com/call518/MCP-PostgreSQL-Ops/commit/50e812c85e60028c5ed47e6fdddf730cc9ade602))
- fix: update script path for MCP Inspector in README.md ([08cd4fb](https://github.com/call518/MCP-PostgreSQL-Ops/commit/08cd4fb526f9a4d7630acac7a365b420c9dd365e))

## [3.2.4](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.2.3...3.2.4) - 2026-03-16

- chore: add pip as a dev dependency in pyproject.toml and uv.lock ([a86d0f8](https://github.com/call518/MCP-PostgreSQL-Ops/commit/a86d0f8b87ae07718a5835ee44b1f336eaf34f2b))

## [3.2.3](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.2.2...3.2.3) - 2026-03-16

- chore(deps): bump fastmcp from 2.14.0 to 2.14.2 ([0db07ac](https://github.com/call518/MCP-PostgreSQL-Ops/commit/0db07ac68a04ce9b035780d996c27f764c9e52db))

## [3.2.2](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.2.1...3.2.2) - 2026-03-16

- ci(deps): bump actions/checkout from 4 to 6 ([51c2c9c](https://github.com/call518/MCP-PostgreSQL-Ops/commit/51c2c9c684de10b0256d4d44f291a04d8a20272d))
- ci(deps): bump actions/setup-python from 5 to 6 ([0c01bf4](https://github.com/call518/MCP-PostgreSQL-Ops/commit/0c01bf47aea2c6f2948584bda7da374debd5c0f3))
- Add Nerq Trust Score badge to README.md for enhanced project visibility ([265113b](https://github.com/call518/MCP-PostgreSQL-Ops/commit/265113be33614cba3aff73011d7c66a502cb837c))

## [3.2.1](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.2.0...3.2.1) - 2026-03-15

- Fix GitHub workflow permissions to restrict GITHUB\_TOKEN to read-only in test.yml ([23a1570](https://github.com/call518/MCP-PostgreSQL-Ops/commit/23a1570d528fe2632a645d06a30f5c05f7fcd4c5))

## [3.2.0](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.1.9...3.2.0) - 2026-03-15

- Bump starlette from 0.48.0 to 0.49.1 ([5eafc5f](https://github.com/call518/MCP-PostgreSQL-Ops/commit/5eafc5f60af19c7e6421e20476c3dd5979160de3))

## [3.1.9](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.1.8...3.1.9) - 2026-03-15

- fix: remove non-existent writeback\_bytes from prompt template ([ae6ff11](https://github.com/call518/MCP-PostgreSQL-Ops/commit/ae6ff11b6fba5d86f6c2d55770b3d42b826fe904))
- fix: final review cleanup before upstream PR ([4ce17bd](https://github.com/call518/MCP-PostgreSQL-Ops/commit/4ce17bd5e16671d45b2edac63730a4f8bc08ce76))
- fix: address final review findings before upstream PR ([f4961f9](https://github.com/call518/MCP-PostgreSQL-Ops/commit/f4961f92db72dbbdea458cf53652ecd50065012e))
- fix: repair corrupt markdown in prompt\_template.md ([8946dba](https://github.com/call518/MCP-PostgreSQL-Ops/commit/8946dba0e2fe69affa0bc76b0f0b63f0a689a9a4))
- fix: use explicit column lists for per-backend I/O queries ([ea57a75](https://github.com/call518/MCP-PostgreSQL-Ops/commit/ea57a75e5e9b96f98e30f0df6ad6d8c986fd8f0e))
- test: replace duplicated query logic with mocked calls to real functions ([a3f0649](https://github.com/call518/MCP-PostgreSQL-Ops/commit/a3f06497ec82910c853742a046574e6917f810c0))
- fix: update prompt template, harden Docker and CI config ([cd91ee9](https://github.com/call518/MCP-PostgreSQL-Ops/commit/cd91ee907f895c9df64550ffebde3b487566952c))
- fix: improve SQL injection patterns and wait\_event\_type fallback ([b6c8e31](https://github.com/call518/MCP-PostgreSQL-Ops/commit/b6c8e31bed0ca376f38ec8ac47f89602701aea18))
- fix: use postgres:18-alpine instead of beta image ([a9a1336](https://github.com/call518/MCP-PostgreSQL-Ops/commit/a9a13362a5aa90c4f26c826d82637f7031716ab7))
- fix: address peer review findings before upstream PR ([82398b5](https://github.com/call518/MCP-PostgreSQL-Ops/commit/82398b573a860e9cf789d784dd562e0b5e261c78))
- test: add comprehensive test suite for PG 12-18 compatibility ([7ae91d9](https://github.com/call518/MCP-PostgreSQL-Ops/commit/7ae91d98c0dd971bdac90d9efe682ffe786c7a7f))
- fix: pg\_stat\_checkpointer introduced in PG 17, not PG 15 ([b5d09b4](https://github.com/call518/MCP-PostgreSQL-Ops/commit/b5d09b45f14c940b95813032538f0e0b6352cc85))
- chore: remove implementation plan from branch ([65b478a](https://github.com/call518/MCP-PostgreSQL-Ops/commit/65b478ab691421f2c5e530c0aa5d3c390294a215))
- fix: correct README documentation inaccuracies ([64a2454](https://github.com/call518/MCP-PostgreSQL-Ops/commit/64a2454c59106fdaf9506d786ea40a55d8ceb09d))
- fix: address peer review findings (critical + important) ([db48da7](https://github.com/call518/MCP-PostgreSQL-Ops/commit/db48da78fd7c4f95b3d8c5be03dc60526f8d2a94))
- fix: fix 3 SQL generation bugs in VersionAwareQueries ([83ea1b4](https://github.com/call518/MCP-PostgreSQL-Ops/commit/83ea1b4aeb5fd7c77aae95ce51c128bd1e267933))
- docs: update README for PostgreSQL 17/18 support ([7074dcc](https://github.com/call518/MCP-PostgreSQL-Ops/commit/7074dcca4bd9cc1320b56bb40648f2d44573039a))
- feat: update VersionAwareQueries for PG 17/18 compatibility ([7f7141b](https://github.com/call518/MCP-PostgreSQL-Ops/commit/7f7141b91610f219f9e4b38cf15afedeea387da7))
- feat: add 4 new PG 17/18 monitoring tools ([20d1665](https://github.com/call518/MCP-PostgreSQL-Ops/commit/20d166528f0f7410977965b28dc9673b8cf7bc78))
- feat: add PG 17/18 version properties and enhance existing tools ([fbebe64](https://github.com/call518/MCP-PostgreSQL-Ops/commit/fbebe6482415ca57060731d5276a4421685a57ca))
- Bump cryptography from 46.0.1 to 46.0.5 ([5d2f9ec](https://github.com/call518/MCP-PostgreSQL-Ops/commit/5d2f9ec9dcfa1378262a86490c08d41ecdbdb261))
- Bump python-multipart from 0.0.20 to 0.0.22 ([db291a3](https://github.com/call518/MCP-PostgreSQL-Ops/commit/db291a3501616f219ffe5805dd7dafe9e77ef624))
- Bump urllib3 from 2.5.0 to 2.6.3 ([1e980b7](https://github.com/call518/MCP-PostgreSQL-Ops/commit/1e980b716f29b20e5d82d7f0e7809d954fc48097))
- Bump fastmcp from 2.12.3 to 2.14.0 ([1fdcc3e](https://github.com/call518/MCP-PostgreSQL-Ops/commit/1fdcc3ee931c08c40dc84f3d1d6a82ff7023cc82))
- Bump werkzeug from 3.1.1 to 3.1.6 ([edd45f4](https://github.com/call518/MCP-PostgreSQL-Ops/commit/edd45f4931a60b39485bdffafed30f109a60cbf8))

## [3.1.8](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.1.7...3.1.8) - 2026-03-09

- ci(deps): bump actions/download-artifact from 7 to 8 ([f316481](https://github.com/call518/MCP-PostgreSQL-Ops/commit/f316481513b8691903c035be9bef4718bc2e90fe))
- ci(deps): bump actions/upload-artifact from 6 to 7 ([14c9dcf](https://github.com/call518/MCP-PostgreSQL-Ops/commit/14c9dcfd0418c7153cc072f4077b84c9e484e6f9))
- fix: update .gitignore to include swap files ([134f24a](https://github.com/call518/MCP-PostgreSQL-Ops/commit/134f24a081bdafb24e5c55dd3dbdf9508bfa4940))

## [3.1.7](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.1.6...3.1.7) - 2026-02-25

- ISSUE-#17 : refactor: enhance authentication argument handling in main function ([9c8f966](https://github.com/call518/MCP-PostgreSQL-Ops/commit/9c8f966680ee44bcf0f7d21c5d031d41d4b7cf9a))

## [3.1.6](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.1.5...3.1.6) - 2026-02-25

- ISSUE-#17 : refactor: improve authentication handling and update README with example secret key ([1a8c8a0](https://github.com/call518/MCP-PostgreSQL-Ops/commit/1a8c8a0522ab13c95b36a55d84573271c957331c))
- ISSUE-#17 : refactor: improve authentication handling and update README with example secret key ([0386fef](https://github.com/call518/MCP-PostgreSQL-Ops/commit/0386feff9bd7d0c9c732f44396cd320cdf1f21e4))

## [3.1.5](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.1.4...3.1.5) - 2026-02-12

- feat(pre-commit): add gitleaks configuration for secret scanning ([81459e6](https://github.com/call518/MCP-PostgreSQL-Ops/commit/81459e6e868f6b8772aeaf647f9e5e9a0e337b07))

## [3.1.4](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.1.3...3.1.4) - 2026-01-27

- docs: update README with OpenWebUI v0.6.22 note; change Docker image version to 0.7.2 in docker-compose.yml ([f414afc](https://github.com/call518/MCP-PostgreSQL-Ops/commit/f414afce7c73db3e7a26d92aca877c9e6e45b633))

## [3.1.3](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.1.2...3.1.3) - 2026-01-27

- ci(docker): streamline image build and tagging process for MCP and MCPO servers ([1a46bdf](https://github.com/call518/MCP-PostgreSQL-Ops/commit/1a46bdfaf6e2b0d96f9c588677a92fa1da0746a9))

## [3.1.2](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.1.1...3.1.2) - 2025-12-16

- ci(deps): bump actions/download-artifact from 6 to 7 ([62a805e](https://github.com/call518/MCP-PostgreSQL-Ops/commit/62a805eee00fd915828ebeca18b5d5604a2a0163))
- ci(deps): bump actions/upload-artifact from 5 to 6 ([fb90420](https://github.com/call518/MCP-PostgreSQL-Ops/commit/fb90420f5a0b4013bbf399acb2f7f5d8ae0f8484))
- ci(deps): bump actions/checkout from 5 to 6 ([724f5a2](https://github.com/call518/MCP-PostgreSQL-Ops/commit/724f5a2989cb9aaef9afa49b65b1c406151e5a73))
- Add Buy Me a Coffee funding option ([1d9762c](https://github.com/call518/MCP-PostgreSQL-Ops/commit/1d9762c90ae521b8b8ccc2d6876bd16ff7650c27))

## [3.1.1](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.1.0...3.1.1) - 2025-10-27

- ci(deps): bump actions/download-artifact from 5 to 6 ([51815e6](https://github.com/call518/MCP-PostgreSQL-Ops/commit/51815e61dd4173bf77a45626be81ad4ed072b4e7))
- ci(deps): bump actions/upload-artifact from 4 to 5 ([a16689f](https://github.com/call518/MCP-PostgreSQL-Ops/commit/a16689fd5a2e057ce2f5ff8fa11a9d7869e5b9c5))

## [3.1.0](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.0.5...3.1.0) - 2025-10-04

- Update Name of MCP-Server ([894e3d7](https://github.com/call518/MCP-PostgreSQL-Ops/commit/894e3d71c2b37f0b2b090169d477dff8b49f8021))

## [3.0.5](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.0.4...3.0.5) - 2025-10-04

- OpenWebUI 도커이미지 버전 고정 :  main -\> 0.6.22 ([0838b2b](https://github.com/call518/MCP-PostgreSQL-Ops/commit/0838b2b86e8cefe17e68c9de24a284f7431423b0))

## [3.0.4](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.0.3...3.0.4) - 2025-10-04

- OpenWebUI 도커이미지 버전 고정 :  main -\> 0.6.22 ([a30735d](https://github.com/call518/MCP-PostgreSQL-Ops/commit/a30735d1f2230156f91b2005094f3ac1dc917a15))
- Update README.md - Adding Custom Tools ([020d8eb](https://github.com/call518/MCP-PostgreSQL-Ops/commit/020d8ebebc72999e04909a37ed81be793287149f))
- Update Badges ([9410307](https://github.com/call518/MCP-PostgreSQL-Ops/commit/941030729a9b04ee6ec025cbe3f3f642e2175bec))
- Add PyPi Badges ([42e37ac](https://github.com/call518/MCP-PostgreSQL-Ops/commit/42e37acded2b1a4536c78d34f5c8cd2627d79e4a))

## [3.0.3](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.0.2...3.0.3) - 2025-09-24

- Remove Smithery.ai ([9f4f9ab](https://github.com/call518/MCP-PostgreSQL-Ops/commit/9f4f9ab7a6619bcc9649d7996ba8927602425e86))

## [3.0.2](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.0.1...3.0.2) - 2025-09-24

- Bugfix - MCP 도커 이미지에서 Smithery 모듈 누락 해결 ([2ac6b80](https://github.com/call518/MCP-PostgreSQL-Ops/commit/2ac6b80e2dcafb1b14e40e768a1ed107f7aa041d))

## [3.0.1](https://github.com/call518/MCP-PostgreSQL-Ops/compare/3.0.0...3.0.1) - 2025-09-24

- Smithery.ai 배포 로직 및 배지 추가 ([7a3f21b](https://github.com/call518/MCP-PostgreSQL-Ops/commit/7a3f21bad41bf09dc805ce22f32d5b39ad9659f4))
- Update README.md ([02d1829](https://github.com/call518/MCP-PostgreSQL-Ops/commit/02d182902f40e25ca5a9a58f6366fb4e0923b948))
- Testing Smithery.ai ([52605c9](https://github.com/call518/MCP-PostgreSQL-Ops/commit/52605c92fd467addd2f8dbb949bda29411086059))

## [3.0.0](https://github.com/call518/MCP-PostgreSQL-Ops/compare/2.0.9...3.0.0) - 2025-09-24

- Upgrade Runtime Python Version : 3.11 -\> 3.12 ([57fb0e0](https://github.com/call518/MCP-PostgreSQL-Ops/commit/57fb0e025fef7de7f189c17c9e3cc540f2d87be9))

## [2.0.9](https://github.com/call518/MCP-PostgreSQL-Ops/compare/2.0.8...2.0.9) - 2025-09-20

- Update docerk-compose : Add "env\_file: .env" ([eae927c](https://github.com/call518/MCP-PostgreSQL-Ops/commit/eae927ccaad5ec8517807f9dc3cd0bd1a09e4202))

## [2.0.8](https://github.com/call518/MCP-PostgreSQL-Ops/compare/2.0.7...2.0.8) - 2025-09-19

- scripts/mcp-server-docker-cmd.sh 환경변수 출력 업데이트 ([a831c98](https://github.com/call518/MCP-PostgreSQL-Ops/commit/a831c984a368a11a67402307e0cb429499a43fc6))
- Update README.md ([f9ec476](https://github.com/call518/MCP-PostgreSQL-Ops/commit/f9ec476a45c50f9418a64cea238c058ab8e7208d))
- Update README.md ([2904f79](https://github.com/call518/MCP-PostgreSQL-Ops/commit/2904f79cf459f4d9aa1b1836b5593596aacafc7f))

## [2.0.7](https://github.com/call518/MCP-PostgreSQL-Ops/compare/2.0.6...2.0.7) - 2025-09-17

- Update docker-compose - Add healthcheck ([d5de65d](https://github.com/call518/MCP-PostgreSQL-Ops/commit/d5de65d69d7e43f830864f35f6934ed5b053e980))

## [2.0.6](https://github.com/call518/MCP-PostgreSQL-Ops/compare/2.0.5...2.0.6) - 2025-09-13

- Enable host.docker.internal ([05266bb](https://github.com/call518/MCP-PostgreSQL-Ops/commit/05266bb8b2ee4b0053f15a30ca8f0509917a7a1e))

## [2.0.5](https://github.com/call518/MCP-PostgreSQL-Ops/compare/2.0.4...2.0.5) - 2025-09-08

- Add Flow Diagram of Quickstart ([dfd56d5](https://github.com/call518/MCP-PostgreSQL-Ops/commit/dfd56d5a87defa0d3b849900208518c319408728))

## [2.0.4](https://github.com/call518/MCP-PostgreSQL-Ops/compare/2.0.3...2.0.4) - 2025-09-08

- ci(deps): bump actions/setup-python from 5 to 6 ([948b1f5](https://github.com/call518/MCP-PostgreSQL-Ops/commit/948b1f5eb33fcd727363258bb0da2cf3eef49163))

## [2.0.3](https://github.com/call518/MCP-PostgreSQL-Ops/compare/2.0.2...2.0.3) - 2025-09-07

- Enhance authentication settings and script robustness across multiple files ([d5d94f5](https://github.com/call518/MCP-PostgreSQL-Ops/commit/d5d94f58a0471157a006232de23e2b1185d3e37d))

## [2.0.2](https://github.com/call518/MCP-PostgreSQL-Ops/compare/2.0.1...2.0.2) - 2025-09-07

- Add FASTMCP\_TYPE environment variable to MCP Inspector launch script ([32b48da](https://github.com/call518/MCP-PostgreSQL-Ops/commit/32b48dafcdddd4496649e5000fcdf226370bb6e0))
- Remove legacy MCP Inspector scripts and replace with updated versions for local and PyPI execution. - Affected files: run-mcp-inspector-local.sh, run-mcp-inspector-pypi.sh - Summary: Deleted old scripts and added new implementations with improved logging and environment handling. ([5865765](https://github.com/call518/MCP-PostgreSQL-Ops/commit/5865765b031357819cbf872223161a0d42b0f2a3))

## [2.0.1](https://github.com/call518/MCP-PostgreSQL-Ops/compare/2.0.0...2.0.1) - 2025-09-07

- Refactor MCP PostgreSQL Operations module for improved execution methods and documentation ([54663e0](https://github.com/call518/MCP-PostgreSQL-Ops/commit/54663e03547d0470511e1ccc2b53c282fc76f658))

## [2.0.0](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.4.5...2.0.0) - 2025-09-07

- Add Bearer token authentication support for streamable-http mode ([ddd6a77](https://github.com/call518/MCP-PostgreSQL-Ops/commit/ddd6a7799d7079075925b961fa8e5b7fdaef244f))

## [1.4.5](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.4.4...1.4.5) - 2025-09-04

- Update server port configuration from 8080 to 8000 in multiple files ([d6febab](https://github.com/call518/MCP-PostgreSQL-Ops/commit/d6febab0fff280aba59a2142612e915e9ce889f7))
- Add Google Analytics tracking code ([68f3897](https://github.com/call518/MCP-PostgreSQL-Ops/commit/68f3897384161e3efe1a3107f60faed1e14ed65e))
- Add remote theme configuration to \_config.yml ([09c606b](https://github.com/call518/MCP-PostgreSQL-Ops/commit/09c606b46943cc57cdf4b61ec1895f7f5c3a29e4))

## [1.4.4](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.4.3...1.4.4) - 2025-08-26

- Update README.md to clarify .env file modification instructions and correct formatting ([a452112](https://github.com/call518/MCP-PostgreSQL-Ops/commit/a452112c3ac1d5a0d1ed93600d2a431d9ea78a3e))

## [1.4.3](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.4.2...1.4.3) - 2025-08-26

- Enhance README.md with environment setup instructions and container status checks ([2054520](https://github.com/call518/MCP-PostgreSQL-Ops/commit/205452097cfe705d69f79096ca49d5f16c9dc085))

## [1.4.2](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.4.1...1.4.2) - 2025-08-26

- Update environment variable loading and enhance docker-compose dependencies ([4f43bf2](https://github.com/call518/MCP-PostgreSQL-Ops/commit/4f43bf2d6631dbd5bc83c325a0dafe13f6436ca3))

## [1.4.1](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.4.0...1.4.1) - 2025-08-26

- Add 'DOCKER\_INTERNAL\_PORT\_POSTGRESQL=5432' for Reset PostgreSQL External Port to '5432' ([ceb86fe](https://github.com/call518/MCP-PostgreSQL-Ops/commit/ceb86fea7491a462871b96f95dcaf12116ab790e))
- Enhance mcp-server-docker-cmd.sh to display additional PostgreSQL environment variables. ([cd55983](https://github.com/call518/MCP-PostgreSQL-Ops/commit/cd55983c073bc236e31c2b857342df0b625b953c))
- Update README.md ([e743b02](https://github.com/call518/MCP-PostgreSQL-Ops/commit/e743b02d4bdf32b4901c0cf9a9db37192422511e))
- Update README.md ([9d467fd](https://github.com/call518/MCP-PostgreSQL-Ops/commit/9d467fd4bfed6fc2402150424322e4bd2239fb22))
- ci(deps): bump actions/checkout from 4 to 5 ([417ef3e](https://github.com/call518/MCP-PostgreSQL-Ops/commit/417ef3ef7807e2d95b67606413e862e27daf9c73))
- Update dependabot configuration for improved dependency management ([517f147](https://github.com/call518/MCP-PostgreSQL-Ops/commit/517f147d867d3403a3d2d0800fcd7f4c63b69729))
- Update README.md - 'Quickstart (5 minutes)' ([07d51aa](https://github.com/call518/MCP-PostgreSQL-Ops/commit/07d51aad540b083e9c59e50091044ca66608c4f1))
- Update README.md - 'Quickstart (5 minutes)' ([3225a68](https://github.com/call518/MCP-PostgreSQL-Ops/commit/3225a683c4d417ab10d8028d6c9dc7f455db26af))
- Update README.md - 'Quickstart (5 minutes)' ([c361759](https://github.com/call518/MCP-PostgreSQL-Ops/commit/c361759516e6a5f141c94cef095692234e6881f8))
- Add Template for SECURITY-POLICY ([745cc09](https://github.com/call518/MCP-PostgreSQL-Ops/commit/745cc09c29e6acc02b7ba232ba7c1d762a7d1a0e))
- Add Template of ISSUE & PR ([4cca33b](https://github.com/call518/MCP-PostgreSQL-Ops/commit/4cca33b72c4d63c61aa7238e1ca13668bf20c473))
- Update README.md ([e29f568](https://github.com/call518/MCP-PostgreSQL-Ops/commit/e29f5681c4d66409b78b597b315c2e955a93ae95))
- Update README.md ([ad382f9](https://github.com/call518/MCP-PostgreSQL-Ops/commit/ad382f954a0eba25c04eafa9d1346d99259a5938))
- Update README.md ([cc104cf](https://github.com/call518/MCP-PostgreSQL-Ops/commit/cc104cfe09b5bb49c0affafd6d332ff93f1fbbcd))
- Update README.md ([768475d](https://github.com/call518/MCP-PostgreSQL-Ops/commit/768475d2ea77782621e07b954ce5195754c4b305))
- Update README.md ([2698025](https://github.com/call518/MCP-PostgreSQL-Ops/commit/269802563a0e2fbc2fee08ba3afa48dec242a63e))
- Update screenshot for Swagger API in img/screenshot-swagger-api.png for improved accuracy and relevance. ([bf7292a](https://github.com/call518/MCP-PostgreSQL-Ops/commit/bf7292aec65b2a9046cbe3398324b41940ab4ca6))
- Refactor feature descriptions in README.md for improved readability and consistency. ([cb78da8](https://github.com/call518/MCP-PostgreSQL-Ops/commit/cb78da8a7d1113105a51fe7c5137365ff0ac7719))
- Refactor README.md for improved clarity and structure in the Overview and Features sections ([603229c](https://github.com/call518/MCP-PostgreSQL-Ops/commit/603229c576f7f404c1f35ba56c60a64e23dfb3ff))
- Refactor features section in README.md for clarity and conciseness ([080bf55](https://github.com/call518/MCP-PostgreSQL-Ops/commit/080bf55acfe4022238e53cab84c4ac2f8509dcbd))
- Remove outdated usage screenshot from README.md for cleaner presentation. ([2e706d0](https://github.com/call518/MCP-PostgreSQL-Ops/commit/2e706d015f257140808b56d6e1e50093184fee07))
- Add DeepWiki badge to README.md for enhanced visibility ([aa5b734](https://github.com/call518/MCP-PostgreSQL-Ops/commit/aa5b7347b21e121dc564fa5b4dd2c2ea4a3e606f))

## [1.4.0](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.3.9...1.4.0) - 2025-08-24

- Update PostgreSQL server configurations in README.md for improved clarity and accuracy ([0cc1e40](https://github.com/call518/MCP-PostgreSQL-Ops/commit/0cc1e409223594e4a687343e6ca2898bf487d64b))

## [1.3.9](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.3.8...1.3.9) - 2025-08-24

- Add configuration example for multiple PostgreSQL instances in README.md ([9faad2b](https://github.com/call518/MCP-PostgreSQL-Ops/commit/9faad2b8314057f17c89efb6d30ab2b6228996b9))

## [1.3.8](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.3.7...1.3.8) - 2025-08-24

- Update README.md to specify PYTHONPATH in environment variables for create-test-data.sql execution ([4842ca4](https://github.com/call518/MCP-PostgreSQL-Ops/commit/4842ca4ac9d0d6e7f4718be36d3ae730b63031cc))
- README.md 문구 없데이트 ([32fb7ad](https://github.com/call518/MCP-PostgreSQL-Ops/commit/32fb7ad2fed93e18d9fed57d83d056874162be54))
- Update docker-compose.yml ([9b9a1ae](https://github.com/call518/MCP-PostgreSQL-Ops/commit/9b9a1ae1df141a2b9f529078a54600e38355504f))

## [1.3.7](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.3.6...1.3.7) - 2025-08-23

- Bugfix - create-test-data.sql 생성 코드 일부 오류 수정 및 create-test-data.sh 사용안되던 오류 수정. 그리고 .env에 PGDATA 환경변수 명시/고정 ([10e0028](https://github.com/call518/MCP-PostgreSQL-Ops/commit/10e00280e6c9a66219aae12a668e6098023d5247))
- create-test-data.sql 에서 Bloat용 샘플 데이터 생성 SQL 제거 ([5bace45](https://github.com/call518/MCP-PostgreSQL-Ops/commit/5bace4591ff1f270cb82c13188233d9e28018aff))
- Update README.md - 샘플 데이터 생성 내역 설명 추가 ([0d55452](https://github.com/call518/MCP-PostgreSQL-Ops/commit/0d55452232b1f6c9251af068b700d9c7f6f71f6b))
- Update README.md - 샘플 데이터 생성 내역 설명 추가 ([9266789](https://github.com/call518/MCP-PostgreSQL-Ops/commit/9266789570a109fea4394d98e0a56b221e09da5c))
- Update README.md ([016ba64](https://github.com/call518/MCP-PostgreSQL-Ops/commit/016ba6476ec692adc6c057f692326f0024fb9f23))
- Update README.md ([7610349](https://github.com/call518/MCP-PostgreSQL-Ops/commit/76103494e05be45fb85f7626825645c135fac3f3))
- Update README.md ([c31ef4e](https://github.com/call518/MCP-PostgreSQL-Ops/commit/c31ef4e23c7cd0ffae845330aa9b973846dc0649))
- Update README.md ([d5834f9](https://github.com/call518/MCP-PostgreSQL-Ops/commit/d5834f9fe016ceb10adfe94d5ffaa3a2aeaeae2d))
- Update README.md ([ffcb940](https://github.com/call518/MCP-PostgreSQL-Ops/commit/ffcb940ea03405df14f0f199b3a19204e18416ac))
- Update README.md ([32e6661](https://github.com/call518/MCP-PostgreSQL-Ops/commit/32e6661164b24b58e0f7adb3b0e3631627caf9f7))
- Update README.md ([386e8b7](https://github.com/call518/MCP-PostgreSQL-Ops/commit/386e8b70fd92679a6036b2ee8cf81397fb64f9c6))
- Update README.md ([6aaae4b](https://github.com/call518/MCP-PostgreSQL-Ops/commit/6aaae4b1babb41992a3a97cd4d73deb0c84b06b1))
- Revert "Update README.md" ([2138e1c](https://github.com/call518/MCP-PostgreSQL-Ops/commit/2138e1ced537858df07b2d75cbd7dbfd4b5e95b1))
- Update README.md ([c39b299](https://github.com/call518/MCP-PostgreSQL-Ops/commit/c39b299a96eb52d83b20036cb90f718fafa1c29a))
- Update README.md ([a00afe5](https://github.com/call518/MCP-PostgreSQL-Ops/commit/a00afe5fe8bfdd90f5abea978f518a097edb8eb3))

## [1.3.6](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.3.5...1.3.6) - 2025-08-23

- BUGFIX - scripts/create-test-data.sql ([829248c](https://github.com/call518/MCP-PostgreSQL-Ops/commit/829248ce9c03023c2d310bfeaaf6c93a2a9cbefa))
- Update README.md ([d55c347](https://github.com/call518/MCP-PostgreSQL-Ops/commit/d55c3473d1e54ac2fcf8eacf779aea6e21723064))
- Update README.md ([624e56f](https://github.com/call518/MCP-PostgreSQL-Ops/commit/624e56f52b0f122b779813d191396a03fbf45048))
- Update README.md ([0876587](https://github.com/call518/MCP-PostgreSQL-Ops/commit/08765874ef120f39e53c8d208d1e6d114af34601))
- Compress Image Size ([24a46eb](https://github.com/call518/MCP-PostgreSQL-Ops/commit/24a46eb7dec34f32b48c15c29fb62066fa95b922))
- Update README.md ([a8a1489](https://github.com/call518/MCP-PostgreSQL-Ops/commit/a8a14895514a48dc9009b1701cf7593ba1604570))
- Update README.md ([26c1dca](https://github.com/call518/MCP-PostgreSQL-Ops/commit/26c1dca420790fe289fa309e6a1da2e79767b8a5))
- Update README.md - Add git clone and directory navigation instructions for setup ([540ca9e](https://github.com/call518/MCP-PostgreSQL-Ops/commit/540ca9efbcf82d34c28c034dfab9e2d9f9b81de8))

## [1.3.5](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.3.4...1.3.5) - 2025-08-23

- Update README.md - Modify installation instructions to clarify starting demo containers and using custom PostgreSQL configuration. ([6f9dd65](https://github.com/call518/MCP-PostgreSQL-Ops/commit/6f9dd65760c2fca5a24e55e2b09a87a10faafb23))
- Update README.md - Update ScreenShots for Autovacuum ([31a9dab](https://github.com/call518/MCP-PostgreSQL-Ops/commit/31a9dab07df65f1e0719369b82866fd4c36ceef8))
- Update README.md - Add ScreenShots for Autovacuum ([48fa377](https://github.com/call518/MCP-PostgreSQL-Ops/commit/48fa37794326014baafff3c13ec25a76fe90abb8))
- Update README.md ([8a2266d](https://github.com/call518/MCP-PostgreSQL-Ops/commit/8a2266db3e68df49b19e3666cc380ddfb61d4baa))
- Add License section to README.md and reorganize related projects list. ([10ffb15](https://github.com/call518/MCP-PostgreSQL-Ops/commit/10ffb15ef0d4b4cdcb9e685cab68f9285c6e6a1c))

## [1.3.4](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.3.3...1.3.4) - 2025-08-23

- Update .gitignore and README.md; add docker-compose.custom-db.yml for new services setup. ([3f43713](https://github.com/call518/MCP-PostgreSQL-Ops/commit/3f43713bf25c4822b6a9a343d6fc8ec8290ee010))
- Update Tools for VACUUM - 'get\_running\_vacuum\_operations'  and 'get\_vacuum\_effectiveness\_analysis' ([a74b478](https://github.com/call518/MCP-PostgreSQL-Ops/commit/a74b478771635b88fe3b653fcd435d7d569c0e1e))

## [1.3.3](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.3.2...1.3.3) - 2025-08-23

- Add New Tools for AutoVacuum - 'get\_autovacuum\_status' and 'get\_autovacuum\_activity' ([92eae46](https://github.com/call518/MCP-PostgreSQL-Ops/commit/92eae4613dc37e19e2996a408de261a1e749f06a))

## [1.3.2](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.3.1...1.3.2) - 2025-08-23

- Add New Tool for Analyze Bloat - 'get\_table\_bloat\_analysis' and 'get\_database\_bloat\_overview' ([b5e773b](https://github.com/call518/MCP-PostgreSQL-Ops/commit/b5e773b4ddbde271fea093c536e6222550de6f8b))
- Updte README.md and prompt\_tempalte.py. Add new screenshot for Claude-Desktop. ([3e2a2d5](https://github.com/call518/MCP-PostgreSQL-Ops/commit/3e2a2d56b024826edd3e2d2ca7113669c211381b))
- Update README.md ([6800347](https://github.com/call518/MCP-PostgreSQL-Ops/commit/680034737fd4a3ca3ef64190054767ed90ffd1bc))
- Update ScreenShots for Claude-Desktop ([2370f93](https://github.com/call518/MCP-PostgreSQL-Ops/commit/2370f93881b766b2b51961ac3938f96fdfe28c73))
- Enhance README.md with new features: added configuration parameter display and Mermaid diagram for customer table relationships. ([82817b4](https://github.com/call518/MCP-PostgreSQL-Ops/commit/82817b45d8c0fecd391cf301e893730c5a9a05f2))

## [1.3.1](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.3.0...1.3.1) - 2025-08-22

- Update PostgreSQL support range: limit to 12–17 : PostgreSQL 18 is still in beta, so support range is adjusted from 12–18 to 12–17 until official release. ([40315f4](https://github.com/call518/MCP-PostgreSQL-Ops/commit/40315f455ba28958c49bbbff600886b51b8be7ea))

## [1.3.0](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.2.6...1.3.0) - 2025-08-22

- BugFix/Update - Compatibility for PostgreSQL-12 ([f31d19b](https://github.com/call518/MCP-PostgreSQL-Ops/commit/f31d19ba8acbaf79bf1ad3873039b34f6311dd8a))
- Update README.md to add a note directing users to the Tool Compatibility Matrix for version compatibility issues. Generated by Copilot. ([9b7f5c3](https://github.com/call518/MCP-PostgreSQL-Ops/commit/9b7f5c3b859343e22e6f98ba1b6e2e1ea3fc59f3))
- Update README.md to enhance tool compatibility section with detailed matrix and descriptions. Generated by Copilot. ([da8d304](https://github.com/call518/MCP-PostgreSQL-Ops/commit/da8d30483379d2495fdad10913490b6430d813ef))
- Update README.md to reorder note about PostgreSQL extensions for clarity. ([af452e0](https://github.com/call518/MCP-PostgreSQL-Ops/commit/af452e0e17f105b27bc171b64ccba2419559a39d))
- Update README.md to simplify warning note about PostgreSQL extensions. Generated by Copilot. ([2867c94](https://github.com/call518/MCP-PostgreSQL-Ops/commit/2867c941428597900e8b3f987817e5a8fd963c79))
- Add RDS/Aurora compatibility section to README.md with usage instructions and SQL examples. Generated by Copilot. ([a4eb946](https://github.com/call518/MCP-PostgreSQL-Ops/commit/a4eb9466ec69a888f66d965aebe67dab4dea9114))
- Add ScreenShot for Claude-Desktop - Relationshitp as Mermaid Diagram ([c2faae3](https://github.com/call518/MCP-PostgreSQL-Ops/commit/c2faae31a0f5002267cd0489b3e2836bad24fb5d))
- Add ScreenShot for Claude-Desktop - Relationshitp as Mermaid Diagram ([f3f5b12](https://github.com/call518/MCP-PostgreSQL-Ops/commit/f3f5b1226af4cd7206c7a991fe329793e4a3606e))

## [1.2.6](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.2.5...1.2.6) - 2025-08-22

- Update some.... ([6aadf9a](https://github.com/call518/MCP-PostgreSQL-Ops/commit/6aadf9a799ebbd98779a3a0391220ae06b2a12c9))
- Add Tool Compatibility Matrix to README.md ([1f99bd6](https://github.com/call518/MCP-PostgreSQL-Ops/commit/1f99bd666be51deaddb7165cf3e475437a23082b))

## [1.2.5](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.2.4...1.2.5) - 2025-08-22

- Add New Tool - 'get\_table\_relationships' ([33e412f](https://github.com/call518/MCP-PostgreSQL-Ops/commit/33e412f2151e67f4a0c9a453404ff1a4698fe4cf))

## [1.2.4](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.2.3...1.2.4) - 2025-08-22

- Add New Tool - 'get\_database\_schema\_info' ([7b4876a](https://github.com/call518/MCP-PostgreSQL-Ops/commit/7b4876a0f9abadb8bb8618f19bdc00fbdb2ae614))

## [1.2.3](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.2.2...1.2.3) - 2025-08-22

- Add New Tool - 'get\_table\_schema\_info' ([3fe928d](https://github.com/call518/MCP-PostgreSQL-Ops/commit/3fe928d8d5f55706e9673c7e521c34e3bff3498e))
- Revert "Add New Tools - 'get\_table\_schema', 'get\_database\_schema\_overview, 'get\_table\_relationships'" ([f532b13](https://github.com/call518/MCP-PostgreSQL-Ops/commit/f532b13bcfc78c2fc22149000e9cdded52df8576))
- Add New Tools - 'get\_table\_schema', 'get\_database\_schema\_overview, 'get\_table\_relationships' ([4d890ba](https://github.com/call518/MCP-PostgreSQL-Ops/commit/4d890badb9791cc8d17e672772ed13866413eac7))

## [1.2.2](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.2.1...1.2.2) - 2025-08-22

- Add MCPO Swagger APIs ScreenShot ([31c672a](https://github.com/call518/MCP-PostgreSQL-Ops/commit/31c672a4c0288824641c61368f1b48d815fcbfe5))

## [1.2.1](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.2.0...1.2.1) - 2025-08-22

- Update README.md ([a29f97d](https://github.com/call518/MCP-PostgreSQL-Ops/commit/a29f97d76616c0253cad1e90e73b6f1750f8bade))
- Refactor Tool Usage Examples section in README for clarity and consistency ([b69ea50](https://github.com/call518/MCP-PostgreSQL-Ops/commit/b69ea50dfff7f8eb7c7a90a0a46637fad9d6c7b5))
- Update README and prompt template for clarity and examples ([91683f9](https://github.com/call518/MCP-PostgreSQL-Ops/commit/91683f92054f93d39ca17e8c712155e6d66db50d))
- Add Example Screenshot for "Show top 10 slowest queries" ([d6afab5](https://github.com/call518/MCP-PostgreSQL-Ops/commit/d6afab56f431fc66cb2964f8682da50a2f91ec0d))
- Update README.md ([9c50c1b](https://github.com/call518/MCP-PostgreSQL-Ops/commit/9c50c1b4f0f22442cc63011c6d6c5aebb936a125))
- Enhance version compatibility description in README for clarity on PostgreSQL support ([f9a0d3c](https://github.com/call518/MCP-PostgreSQL-Ops/commit/f9a0d3c1e45b0f3e271cdc92e339a067ff4ec2e6))

## [1.2.0](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.1.7...1.2.0) - 2025-08-22

- Enhance PostgreSQL version handling and documentation for improved clarity on features specific to version 15 ([c662c87](https://github.com/call518/MCP-PostgreSQL-Ops/commit/c662c876bb215246f074bdf9d4816a5d28d10f34))
- Supported Versions - PostgreSQL 12, 13, 14, 15, 16, 17, 18 ([de2f6d7](https://github.com/call518/MCP-PostgreSQL-Ops/commit/de2f6d70661455041e05ab5004da22d8a4c67a1f))

## [1.1.7](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.1.6...1.1.7) - 2025-08-22

- Update README to enhance PostgreSQL configuration verification method for statistics collection ([9c7bc4d](https://github.com/call518/MCP-PostgreSQL-Ops/commit/9c7bc4dd648ff75d74b8360049d3c781a8f08ba2))

## [1.1.6](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.1.5...1.1.6) - 2025-08-22

- Enhance PostgreSQL configuration in README and docker-compose for improved statistics collection ([ea5e1fc](https://github.com/call518/MCP-PostgreSQL-Ops/commit/ea5e1fc1a5f5b4e6946a161b6000afc9663adeee))
- Update README to enhance PostgreSQL configuration guidance for statistics collection methods ([282e0d6](https://github.com/call518/MCP-PostgreSQL-Ops/commit/282e0d61b78f2232188d0686af6368ab89d69459))
- Update README and SQL scripts to enhance PostgreSQL configuration guidance and generate statistics for new MCP tools ([975d6c5](https://github.com/call518/MCP-PostgreSQL-Ops/commit/975d6c519e722ce81685c30925f8d4c1f53ddee6))

## [1.1.5](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.1.4...1.1.5) - 2025-08-22

- Fix parameter placeholder in get\_index\_io\_stats for PostgreSQL compatibility ([84f0561](https://github.com/call518/MCP-PostgreSQL-Ops/commit/84f056130661fc04cf66beb362a2c0ac69e3ab0c))

## [1.1.4](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.1.3...1.1.4) - 2025-08-22

- Fix parameter placeholder in get\_table\_io\_stats for PostgreSQL compatibility ([526e9e1](https://github.com/call518/MCP-PostgreSQL-Ops/commit/526e9e1b5ae8e0fed02e78f7ca09fa67dad9799e))

## [1.1.3](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.1.2...1.1.3) - 2025-08-22

- Update README.md to reflect PostgreSQL 16 compatibility and add roadmap for future support ([50787c8](https://github.com/call518/MCP-PostgreSQL-Ops/commit/50787c85ae8e6f54dfe988d950d2783e7abb00ad))
- Fix rounding logic in get\_user\_functions\_stats for accurate metrics calculation ([7704063](https://github.com/call518/MCP-PostgreSQL-Ops/commit/770406307de988664b53cac1160cb8fa5c3e5a97))

## [1.1.2](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.1.1...1.1.2) - 2025-08-22

- Update mcp\_main.py to support PostgreSQL 16 features and improve replication status queries ([4283c4b](https://github.com/call518/MCP-PostgreSQL-Ops/commit/4283c4b50d4d86b9d8804ee3ebe0075c7018db12))

## [1.1.1](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.1.0...1.1.1) - 2025-08-22

- Bugfix of New Tools - Round Numeber Issue ([9baa910](https://github.com/call518/MCP-PostgreSQL-Ops/commit/9baa91072a501a31eb94f111f14eda7788b956b8))

## [1.1.0](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.0.8...1.1.0) - 2025-08-22

- Fix healthcheck command in postgres service to include port specification ([10e4165](https://github.com/call518/MCP-PostgreSQL-Ops/commit/10e4165db81386aff97bdf8d0a199f1bd89d22ad))
- Mifor Update - docker-compose.yml ([65d8115](https://github.com/call518/MCP-PostgreSQL-Ops/commit/65d811501bf931ffb1fe1ddbd365cfd32cc74e84))
- Add New Tools ([1564d94](https://github.com/call518/MCP-PostgreSQL-Ops/commit/1564d94f85a4e7c0b8afcecd1977c320c79b7876))
- Update README.md ([5d1c44b](https://github.com/call518/MCP-PostgreSQL-Ops/commit/5d1c44b8772c6d9701e52c9cc2a09c032c257315))
- Update README.md ([17fbe9c](https://github.com/call518/MCP-PostgreSQL-Ops/commit/17fbe9cb9ade1bc40ae8ea4815f514617da49d99))
- Add contributing guidelines to README.md ([b18126d](https://github.com/call518/MCP-PostgreSQL-Ops/commit/b18126d4d0656181b930d1354c2846baa989b379))
- Update README.md ([5d26e63](https://github.com/call518/MCP-PostgreSQL-Ops/commit/5d26e63b047ff4f9b04ce0d8993cd8c14c655aa6))
- Update README.md ([c832ae5](https://github.com/call518/MCP-PostgreSQL-Ops/commit/c832ae57d7c3079c534c7adfcc1b6228333cf2f4))
- Update README.md ([8a5834c](https://github.com/call518/MCP-PostgreSQL-Ops/commit/8a5834c13a9a3cbc40ef83aaf0c117cf58f9bc4c))
- Update README.md ([36b93d9](https://github.com/call518/MCP-PostgreSQL-Ops/commit/36b93d9f2d9d39f916832a6197ea850180584e26))
- Update README.md ([38a6a40](https://github.com/call518/MCP-PostgreSQL-Ops/commit/38a6a401bf97596d517768d227a9f9e63529b30f))
- Update README.md ([01330d0](https://github.com/call518/MCP-PostgreSQL-Ops/commit/01330d05b260348e0ebc233752f4be593de6d6e5))
- Update README.md ([a91c7dc](https://github.com/call518/MCP-PostgreSQL-Ops/commit/a91c7dcbbb0ff4cd6ccc9abcd1f86d8409daf246))

## [1.0.8](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.0.7...1.0.8) - 2025-08-21

- Add Tool for WAL, Replication - get\_wal\_status, get\_replication\_status ([8a10c9e](https://github.com/call518/MCP-PostgreSQL-Ops/commit/8a10c9efcab419d5bd22156d990c829cd37bfd7c))

## [1.0.7](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.0.6...1.0.7) - 2025-08-21

- Add Tool for Lock/DeadLock Monitoring ([779bff5](https://github.com/call518/MCP-PostgreSQL-Ops/commit/779bff55eff27a62fe90b1760b3be0f87a2ae02e))
- Update README.md ([af40fe7](https://github.com/call518/MCP-PostgreSQL-Ops/commit/af40fe77d3d423d24ba7b7544dec2b75c398f42e))

## [1.0.6](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.0.5...1.0.6) - 2025-08-21

- Update Example Queries ([c7c7a22](https://github.com/call518/MCP-PostgreSQL-Ops/commit/c7c7a2237b399ca91c2b5a3496835c2f4514b8df))
- Update Badges ([129d8d5](https://github.com/call518/MCP-PostgreSQL-Ops/commit/129d8d5ca8385d1f97ec04356a8cdb3950912dd1))
- Update README.md - Command Line Usage ([409ad5e](https://github.com/call518/MCP-PostgreSQL-Ops/commit/409ad5e3a6970e1b425efc1e6f7d57f7148fa188))
- Update README.md ([b2bac9b](https://github.com/call518/MCP-PostgreSQL-Ops/commit/b2bac9b4ea86dd55c7548f4c466f415f0d17a1e4))

## [1.0.5](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.0.4...1.0.5) - 2025-08-21

- Update README.md for pg\_stat\_statements and pg\_stat\_monitor ([f47ee67](https://github.com/call518/MCP-PostgreSQL-Ops/commit/f47ee6712b048d41d275c176741b74ab9bf9f515))
- Update .env.example ([fd33bf8](https://github.com/call518/MCP-PostgreSQL-Ops/commit/fd33bf8c71c4c40e9309bb71593c9b3d40f64c9b))
- Updata README.md ([4329115](https://github.com/call518/MCP-PostgreSQL-Ops/commit/43291152eae0203cd77d291888b7a29af02957b5))
- Updata README.md ([5691372](https://github.com/call518/MCP-PostgreSQL-Ops/commit/56913725ca86413a3c6e96a45dac03fba9ab441d))

## [1.0.4](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.0.3...1.0.4) - 2025-08-21

- Fix/Update QuickStart in README.md ([dab13ab](https://github.com/call518/MCP-PostgreSQL-Ops/commit/dab13abb579559e358348f5730dc7fccbde97ce8))
- Fix/Update QuickStart in README.md ([92d97d1](https://github.com/call518/MCP-PostgreSQL-Ops/commit/92d97d1848cca9f755c898ebb089f96a90b2915c))

## [1.0.3](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.0.2...1.0.3) - 2025-08-21

- Fix QuickStart in README.md ([f81cdab](https://github.com/call518/MCP-PostgreSQL-Ops/commit/f81cdabaa21a69d774f2ebeba6365dffc74ad00b))

## [1.0.2](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.0.1...1.0.2) - 2025-08-21

- Updte contents of Claude-Desktop ([b1fef1e](https://github.com/call518/MCP-PostgreSQL-Ops/commit/b1fef1e633b0d845b207de1096ea4c1dc7281aa4))
- Fix heading formatting for Local Source options in README.md. ([1dd82f1](https://github.com/call518/MCP-PostgreSQL-Ops/commit/1dd82f1a2dfa1b586b0cf45602837e2cdde1b8e0))
- Update README.md to enhance Claude Desktop integration examples and configuration details. Generated by Copilot. ([0dbde87](https://github.com/call518/MCP-PostgreSQL-Ops/commit/0dbde874d8645cb43a4f298e3c2d54e9c7e8554c))

## [1.0.1](https://github.com/call518/MCP-PostgreSQL-Ops/compare/1.0.0...1.0.1) - 2025-08-20

- Add horizontal rule before Quick start section in README.md. Generated by Copilot. ([9babd08](https://github.com/call518/MCP-PostgreSQL-Ops/commit/9babd08ee88797ef5855e56fd97e60b6ad37264f))
- Update screenshot-000.png to reflect recent UI changes. Generated by Copilot. ([24181b6](https://github.com/call518/MCP-PostgreSQL-Ops/commit/24181b6e4ece2b4e873df822eca62001161018a6))
- Add .github/copilot-instructions.md ([5f46774](https://github.com/call518/MCP-PostgreSQL-Ops/commit/5f467741ed8873f48919d61188ade7e5ce9c7bad))
- Update README.md to clarify default database behavior in Docker environments ([1f0a86c](https://github.com/call518/MCP-PostgreSQL-Ops/commit/1f0a86cc01f9b3a413e17289e5d4c1b7348eb4d9))

## [1.0.0](https://github.com/call518/MCP-PostgreSQL-Ops/compare/0.0.9...1.0.0) - 2025-08-20

- Add .env in .gitignore ([d64fb98](https://github.com/call518/MCP-PostgreSQL-Ops/commit/d64fb985a56dfaf8dcaef65a7f2939941bcc4b0c))

## [0.0.9](https://github.com/call518/MCP-PostgreSQL-Ops/compare/0.0.8...0.0.9) - 2025-08-20

- Add .env in .gitignore ([ac70c22](https://github.com/call518/MCP-PostgreSQL-Ops/commit/ac70c224d94a189e65b1e5a2e768618a2b437463))

## [0.0.8](https://github.com/call518/MCP-PostgreSQL-Ops/compare/0.0.7...0.0.8) - 2025-08-20

- Merge Example Queries in README.md ([9dad4bb](https://github.com/call518/MCP-PostgreSQL-Ops/commit/9dad4bbb06b10f9cc934ff60cacc2ce8a69404bf))
- Update README.md ([41c461f](https://github.com/call518/MCP-PostgreSQL-Ops/commit/41c461f7ef041a68a8950af6221536579033eadf))

## [0.0.7](https://github.com/call518/MCP-PostgreSQL-Ops/compare/0.0.6...0.0.7) - 2025-08-20

- Update code for Exporting .env in scripts/mcp-server-docker-cmd.sh ([c2f90c5](https://github.com/call518/MCP-PostgreSQL-Ops/commit/c2f90c5d1a4509f114da9c42fe1482fd134e3b76))

## [0.0.6](https://github.com/call518/MCP-PostgreSQL-Ops/compare/0.0.5...0.0.6) - 2025-08-20

- UPDATE .env.example and README.md ([ff72b17](https://github.com/call518/MCP-PostgreSQL-Ops/commit/ff72b176de660f148c62c0fe33d9ea1302d00c0f))

## [0.0.5](https://github.com/call518/MCP-PostgreSQL-Ops/compare/0.0.4...0.0.5) - 2025-08-20

- Update README.md for Install/Setup of pg\_stat\_statements and pg\_stat\_monitor ([dda37e4](https://github.com/call518/MCP-PostgreSQL-Ops/commit/dda37e4eb1853d4c9399443929348f8801978f8e))

## [0.0.4](https://github.com/call518/MCP-PostgreSQL-Ops/compare/0.0.3...0.0.4) - 2025-08-20

- Add Section for Example Queries ([638ba6c](https://github.com/call518/MCP-PostgreSQL-Ops/commit/638ba6c8bc04aa27235d29caab3ea9793912482d))

## [0.0.3](https://github.com/call518/MCP-PostgreSQL-Ops/compare/0.0.1...0.0.3) - 2025-08-20

- BUGFIX pypi-publish.yml - Get Tag Version Bug ([26cd968](https://github.com/call518/MCP-PostgreSQL-Ops/commit/26cd968a25cee79a399eedb636414e8b9f256455))
- Update README.md ([3a7a010](https://github.com/call518/MCP-PostgreSQL-Ops/commit/3a7a010ef5a41b366ec701c8d6181ae4dde98797))
- BUGFIX pypi-publish.yml - Remove copy mcp-config.json ([09bf2be](https://github.com/call518/MCP-PostgreSQL-Ops/commit/09bf2beee58bc20589fa56b3693704761822ff98))
- Inspector 테스트 최초 통과 ([0c6c2ec](https://github.com/call518/MCP-PostgreSQL-Ops/commit/0c6c2ec461c77cfbba430ef5d8c747d637ad1cc2))
- 각 tool별로 database 이름 지정 파라메터 추가 ([69d02b5](https://github.com/call518/MCP-PostgreSQL-Ops/commit/69d02b5ff50a1d72f4ac901a10174d2a929905e3))
- Tools 기본 동작 확인됨. (추가 보완은 필요) ([5aa0fb3](https://github.com/call518/MCP-PostgreSQL-Ops/commit/5aa0fb320a5869d40eb95892c08e7b1ea80c97a5))
- .env 정보로 MCP서버 기동까지 확인함. ([8bbabff](https://github.com/call518/MCP-PostgreSQL-Ops/commit/8bbabff711ce16cf9da9e4624385c224a249c6ac))
- 전체 컨테이너 기본적인 기동만 확인 ([f4f1348](https://github.com/call518/MCP-PostgreSQL-Ops/commit/f4f134874f0dc74810dc7c372367cd0f28ce22ff))
- Tool 작성 직전, 기본 환경 설저 완료 ([6e6f297](https://github.com/call518/MCP-PostgreSQL-Ops/commit/6e6f297a2a6c42c4ea407dfd11b3ea43e10808c6))
- Update ([ebdb89b](https://github.com/call518/MCP-PostgreSQL-Ops/commit/ebdb89bbc2d200e830ed8499069b071776ffd1b8))
- Update README.md, docker-compose.yml, .env ([e51f10f](https://github.com/call518/MCP-PostgreSQL-Ops/commit/e51f10feef1d30d49953585727ce58bd772474d6))
- Add Dockerfiles and build scripts. ([c0c42c9](https://github.com/call518/MCP-PostgreSQL-Ops/commit/c0c42c95685811c25dc05cfe39ab81a420a97404))
- Add 'docker-compose.yml' for PostgreSQL-17 with pg\_stat\_statements, pg\_stat\_monitor ([8c0e987](https://github.com/call518/MCP-PostgreSQL-Ops/commit/8c0e98747fd5818e271613d9728dbc319e7ea9d1))

## [0.0.1](https://github.com/call518/MCP-PostgreSQL-Ops/commits/0.0.1) - 2025-08-19

- Apply rename-template.sh ([e2dea2c](https://github.com/call518/MCP-PostgreSQL-Ops/commit/e2dea2ce77277af8ecced7786fa748f41aa86dcf))
- Add all ([b01ca0a](https://github.com/call518/MCP-PostgreSQL-Ops/commit/b01ca0ad93d43e7a440c74ffe905f6fbe5204737))
- first commit ([0e25a9a](https://github.com/call518/MCP-PostgreSQL-Ops/commit/0e25a9a3e19bc475f90dd36a46e5dd4553b25f43))
