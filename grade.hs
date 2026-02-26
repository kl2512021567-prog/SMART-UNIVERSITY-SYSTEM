import System.Environment (getArgs)
import Data.List (maximumBy)
import Data.Ord (comparing)
import Text.Printf (printf)

-- Student = (ID, Name, Grades)
type Student = (String, String, [Int])

-- Split a string by a delimiter (e.g. comma)
splitBy :: Char -> String -> [String]
splitBy _ [] = [""]
splitBy delim (c:cs)
  | c == delim = "":rest
  | otherwise  = (c:head rest) : tail rest
  where
    rest = splitBy delim cs

-- Parse CSV line:
-- ID,Name,85,78,90
parseLine :: String -> Student
parseLine line =
  let parts = splitBy ',' line
      sid   = parts !! 0
      name  = parts !! 1
      gs    = map read (drop 2 parts) :: [Int]
  in (sid, name, gs)

-- Calculate average grade
average :: [Int] -> Double
average gs = fromIntegral (sum gs) / fromIntegral (length gs)

-- Convert to (ID, Name, Average)
studentAverage :: Student -> (String, String, Double)
studentAverage (sid, name, gs) = (sid, name, average gs)

-- Distinction: average > 80
isDistinction :: (String, String, Double) -> Bool
isDistinction (_, _, avg) = avg > 80

-- Top student by average
topStudent :: [(String, String, Double)] -> (String, String, Double)
topStudent = maximumBy (comparing (\(_, _, a) -> a))

-- Print line separator
printLine :: IO ()
printLine = putStrLn "----------------------------------------------------------"

-- Print header row
printHeader :: IO ()
printHeader = do
  printf "| %-10s | %-25s | %-8s |\n" "ID" "Name" "Average"
  printLine

-- Print student row
printRow :: (String, String, Double) -> IO ()
printRow (sid, name, avg) =
  printf "| %-10s | %-25s | %8.2f |\n" sid name avg

-- MAIN
main :: IO ()
main = do
  args <- getArgs
  case args of
    [csvPath] -> do
      content <- readFile csvPath
      let rawLines = filter (not . null) (lines content)
      let students = map parseLine rawLines
      let avgs = map studentAverage students

      printLine
      printf "%28s\n" "HASKELL GRADE ANALYSIS"
      printLine
      printHeader
      mapM_ printRow avgs
      printLine

      let d = filter isDistinction avgs
      putStrLn "\nDISTINCTION STUDENTS (Average > 80):"
      if null d
        then putStrLn "- None"
        else mapM_ (\(sid,name,avg) -> printf "- %s (%s): %.2f\n" name sid avg) d

      let (tsid, tname, tavg) = topStudent avgs
      putStrLn "\nTOP STUDENT:"
      printf "%s (%s): %.2f\n" tname tsid tavg

    _ -> putStrLn "Usage: gradeModule.exe <grades.csv>"