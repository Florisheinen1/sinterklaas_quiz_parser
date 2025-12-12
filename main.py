import csv
import sys
from collections import Counter
import random
import pandas as pd
import string

OUTPUT_FILE = "output.xlsx"
MAX_ANSWERS_PER_QUESTION = 5
MIN_ANSWERS_PER_QUESTION = 2

def parse_answers_from_csv(filename: str) -> dict[str, list[str]]:
	"""
		- Iterates over CSV file,
		- Collects questions and corresponding answers
		- returns result
	"""
	with open(filename, "r") as file:
		reader = csv.reader(file)

		lines = [x[1:] for x in reader]

		all_answers = {}

		for (q_nr, question) in enumerate(lines[0]):
			
			answers_of_question = [line[q_nr] for line in lines[1:]]
			all_answers[question] = answers_of_question
		
		return all_answers
	
def split_right_and_wrong_answers(answers: list[str]) -> tuple[list[str], dict[str, int]]:
	"""
		- Counts all answers
		- The most occurring answers are correct, the rest is wrong
		- Splits them in separate lists
		- Returns the (right, wrong) answers with frequencies
	"""
	counted = Counter(answers)
	max_occurrence = max([counted[x] for x in counted])

	right_answers: list[str] = [answer for (answer, occurrence) in counted.items() if occurrence == max_occurrence]
	wrong_answers: dict[str, int] = {answer: occurrence for (answer, occurrence) in counted.items() if occurrence != max_occurrence}

	return (right_answers, wrong_answers)

def cut_off_too_many_answers(answers: tuple[list[str], dict[str, int]], max_n_answers: int) -> tuple[list[str], dict[str, int]]:
	"""
		- Some quizes only allow 4 answers per question in multiple choice
		- But we "could" have 14 right answers...
		- This randomly picks the top #`max_n_answer` answers, right or wrong
		- And "skips" the other ones
		- Returns the result
	"""

	right, wrong = answers

	if len(right) > max_n_answers:
		# We need to cut off right answers here
		print("Warning: Had to omit some correct answers due to max answer limit of:", max_n_answers)
		picked_answers = random.sample(sorted(right), max_n_answers)
		# That leaves no space for wrong answers
		return (picked_answers, [])
	
	if len(right) + len(wrong.keys()) > max_n_answers:
		# We need to cut off some wrong answers
		# Keep the most occurring wrong answers
		# Randomly pick from the most occurring if necessary
		n_wrong_answers_needed: int = max_n_answers - len(right)

		cutoff_frequency: int = sorted(wrong.values(), reverse=True)[n_wrong_answers_needed - 1]

		# All answers with higher than cutoff frequency should definitely be included
		guaranteed_answers = [answer for (answer, frequency) in wrong.items() if frequency > cutoff_frequency]
		on_the_boundary_answers = [answer for (answer, frequency) in wrong.items() if frequency == cutoff_frequency]

		n_allowed_boundary_answers = n_wrong_answers_needed - len(guaranteed_answers)
		picked_boundary_answers = random.sample(on_the_boundary_answers, n_allowed_boundary_answers)

		# Merge guaranteed and picked boundary answers and their frequencies
		wrong_cut_off = {answer: frequency for (answer, frequency) in wrong.items() if answer in guaranteed_answers + picked_boundary_answers}

		return (right, wrong_cut_off)

	# Otherwise, all answers are allowed
	return answers

def duplicate_single_answers(answers: tuple[list[str], dict[str, int]], min_n_answers: int) -> tuple[list[str], dict[str, int]]:
	"""
		- Some quizes require at least 2 options in multiple choice
		- When only 1 answer exists, we simply need to duplicate it!
	"""
	right, wrong = answers

	if len(right) + len(wrong.keys()) < min_n_answers:
		# We have too few answers
		# TODO: If minimum is > 2 answers, and there is one correct and one incorrect answer, this function will not suffice
		assert(len(right) == 1 and len(wrong.keys()) == 0)

		print("Duplicated only answer:", right[0])

		return (right * min_n_answers, {})
	
	return answers


def format_answers_to_text(answers: dict[str, tuple[list[str], list[str]]]):
	"""
		- Prints all questions and answers pretty to console
		- Can be copied and pasted into "Wayground"'s quiz creator,
		- Which uses AI to parse this output
	"""
	print("Output: \n\n")
	for question in answers:
		print(question)

		answer_texts: list[str] = []

		for correct in answers[question][0]:
			text = correct + " (correct)"
			answer_texts.append(text)
		for wrong in answers[question][1]:
			answer_texts.append(wrong)

		random.shuffle(answer_texts)

		alphs = list(string.ascii_lowercase)

		for (num, answer) in enumerate(answer_texts):
			answer = alphs[num] + ") " + answer
			print(answer)
		print()

		
def format_to_quiz_question_object(question: str, answers: tuple[list[str], list[str]]) -> dict:
	correct_answers, incorrect_answers = answers
	all_options = correct_answers + incorrect_answers

	# Create the base quiz object
	quiz_obj = {
		"Question": question,
		"Time (seconds)": str(30),
	}

	# Add options with numbering (1-based)
	for i, option in enumerate(all_options, 1):
		quiz_obj[f"Option {i}"] = option

	# Calculate correct answer indices (1-based)
	# Since correct answers come first in our combined list
	correct_indices = list(range(1, len(correct_answers) + 1))
	quiz_obj["Correct Answers"] = ",".join(str(idx) for idx in correct_indices)

	return quiz_obj


def format_answers_to_excel_file(answers: dict[str, tuple[list[str], list[str]]], output_filename: str):
	"""
		Create an Excel file with three multiple choice questions.
		TODO: Kind of an untested function. Thought I needed it, but the text output was fine
	"""

	quiz_data = [
		format_to_quiz_question_object(question, answers[question]) for question in answers
	]

	# Convert to DataFrame
	df = pd.DataFrame(quiz_data)

	# Save to Excel
	df.to_excel(output_filename, index=False, sheet_name="Quiz Questions")

	print("Created XLSX file: ", output_filename)


if __name__ == "__main__":
	if len(sys.argv) < 2:
		print("Please enter filename of downloaded CSV file of quiz responses")
		quit()

	filename = sys.argv[1]

	all_answers = parse_answers_from_csv(filename)

	fixed_answers: dict[str, tuple[list[str], list[str]]] = {}

	for question in all_answers:
		answers = all_answers[question]
		split = split_right_and_wrong_answers(answers)
		cut_off = cut_off_too_many_answers(split, MAX_ANSWERS_PER_QUESTION)
		duplicated_right, duplicated_wrong = duplicate_single_answers(cut_off, MIN_ANSWERS_PER_QUESTION)

		answers_without_frequency = duplicated_right, list(duplicated_wrong.keys())

		fixed_answers[question] = answers_without_frequency

	format_answers_to_text(fixed_answers)
	
	
