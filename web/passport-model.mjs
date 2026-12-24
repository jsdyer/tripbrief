export function matchingYears(editions, current) {
  return editions.filter(e=>e.measure===current.measure);
}
export function compare(edition, destination) {
  const value=edition.rows.find(([name])=>name===destination)?.[1];
  if(value==null)return null;
  return {value,rank:1+edition.rows.filter(([,n])=>n>value).length};
}
export function challenge(edition, target, guess) {
  const wanted=edition.rows[target-1][1];
  const answers=edition.rows.filter(([,v])=>v===wanted).map(([name])=>name);
  return {answers,correct:answers.includes(guess),count:wanted,rank:compare(edition,answers[0]).rank};
}
