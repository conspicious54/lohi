import {room} from '../Bridge/Source/RoomKit.mjs'
import {arrival} from './Arrival.mjs'
import {writeFileSync} from 'node:fs'
const k=room('Arrival',.402,205.975,-14.22,-45)
arrival(k)
writeFileSync('ArrivalAligned.hall',k.serialize(),{flag:'wx'})
