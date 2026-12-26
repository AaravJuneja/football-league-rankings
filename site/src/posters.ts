export const posters = {
  loop: 'Through the middle', knit: 'Away days', bend: 'Switch play',
  fold: 'Home and away', rush: 'Down the tunnel', runs: 'Off the ball',
  ultra: 'World in motion', arch: 'Over the wall', orbit: 'Spin doctor',
};
export type Cover = keyof typeof posters;
export const covers = Object.keys(posters) as Cover[];
const editions = {loop: '01', knit: '05', bend: '07', fold: '08', rush: '09', runs: '10', ultra: '12', arch: '13', orbit: '15'};
export const number = (cover: Cover) => editions[cover];
