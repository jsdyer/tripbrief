// These are shortcuts only. All available currencies remain selectable independently.
const shortcuts={
  AUD:'AU CX CC NF KI NR TV', BRL:'BR', CAD:'CA', CHF:'CH LI', CNY:'CN', CZK:'CZ',
  DKK:'DK GL FO', EUR:'AT BE BG HR CY EE FI FR DE GR IE IT LV LT LU MT NL PT PT-20 SK SI ES AD MC SM VA ME XK GF GP MQ RE YT BL MF PM AX',
  GBP:'GB', HKD:'HK', HUF:'HU', IDR:'ID', ILS:'IL', INR:'IN', ISK:'IS', JPY:'JP',
  KRW:'KR', MXN:'MX', MYR:'MY', NOK:'NO', NZD:'NZ CK NU TK', PHP:'PH', PLN:'PL',
  RON:'RO', SEK:'SE', SGD:'SG', THB:'TH', TRY:'TR',
  USD:'US PR GU AS MP VI EC FM MH PW TC VG TL BQ', ZAR:'ZA'
};
export function currencyFor(destination){
  return Object.keys(shortcuts).find(code=>shortcuts[code].split(' ').includes(destination));
}
export function quote(days,base,code,amount,duration,period){
  if(!Number.isFinite(amount)||amount<=0||!Number.isInteger(duration)||duration<1)return null;
  const dates=Object.keys(days).sort().filter(date=>days[date][base]>0&&days[date][code]>0);
  if(!dates.length)return null;
  const end=dates.at(-1), cutoff=Date.parse(end)-period*86400000;
  const start=dates.findLastIndex(day=>Date.parse(day)<=cutoff);
  const series=dates.slice(Math.max(0,start)).map(day=>({day,value:amount*days[day][code]/days[day][base]}));
  const total=series.at(-1).value;
  return {end,series,total,daily:total/duration,change:(total/series[0].value-1)*100};
}
