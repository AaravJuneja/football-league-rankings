export const posters = {
  loop: 'Through the middle', bend: 'Switch play', fold: 'Home and away',
  runs: 'Off the ball', ultra: 'World in motion', arch: 'Over the wall',
};
export type Cover = keyof typeof posters;
export const covers = Object.keys(posters) as Cover[];
const editions = {loop: '01', bend: '07', fold: '08', runs: '10', ultra: '12', arch: '13'};
export const number = (cover: Cover) => editions[cover];
