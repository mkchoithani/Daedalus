# Contributing to Daedalus

Thanks for your interest. Daedalus is a bootstrapped, open-source project, and it is still at the **planning stage**: there is no code yet. The most useful contributions right now are knowledge, data and honest feedback on the plan in the [README](README.md).

## Ways to help now

| What | Examples |
|---|---|
| **Feedback on the plan** | A stage that's harder (or easier) than the README says, a missing risk, a better approach |
| **Motor data** | Specs for hobby servos, steppers and small brushless motors: stall and rated torque, speed, voltage, weight, price, where to buy |
| **Robot templates** | Proven printable arms or grippers with an open license that could become design templates |
| **Test tasks** | Short phone videos of simple tabletop tasks (pick, place, sort, insert), plus a sentence describing the task |
| **Sim-to-real experience** | What worked or failed when you moved a policy from simulation to a real low-cost robot |
| **Tool knowledge** | Practical notes on Isaac Lab, MuJoCo, LeRobot, π0-class models, build123d, URDF / MJCF or slicer profiles |

## How to contribute

1. **Search the [issues](https://github.com/mkchoithani/Daedalus/issues) first** in case someone has already raised it.
2. **[Open an issue](https://github.com/mkchoithani/Daedalus/issues/new/choose)** describing the idea, data or problem. There are forms for plan feedback, motor data, robot templates and test task videos; a blank issue is fine for anything else. For anything larger than a typo, please discuss it in an issue before opening a pull request.
3. **Pull requests:** fork the repo, make your change on a branch, and open a pull request that links the issue and says what changed and why. Keep each pull request to one topic.

### Data and media

- Only submit data, designs or videos that you have the right to share under the MIT license.
- Cite the source of motor specs (a datasheet link is ideal).
- Videos must not show other people's faces or anything private without their consent.

## When code arrives

Code conventions (language versions, formatting, tests, project layout) will be added here with the first Phase 0 code. Until then, follow the design principles in the README:

- narrow scope first: tabletop arm with a gripper
- proven templates over invented designs
- one typed robot spec shared by every stage
- an automatic check after every stage

## License

By contributing, you agree that your contributions are licensed under the project's [MIT license](LICENSE).

## Code of conduct

Everyone taking part in Daedalus is expected to follow the [code of conduct](CODE_OF_CONDUCT.md). In short: be respectful, critique ideas rather than people, and help newcomers.
